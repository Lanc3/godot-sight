from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import yaml

from .bridge import call_bridge_method
from .playwrite_replay_plan import (
    contamination_from_bridge,
    contamination_warnings,
    plan_playwrite_replay,
    resolve_speed_multiplier,
)
from .run_artifacts import capture_runtime_logs_tail, new_run_id, write_command_report, write_run_artifacts
from .run_stop import read_runtime_state, stop_project

SUPPORTED_SCHEMA_VERSION = "1"
PLAYWRITE_LOG_HEADER = [
    "# Godot Sight playwrite log",
    "#",
    "# Playwrite replay talks to a running Godot process via the localhost bridge.",
    "# This file is a tail snapshot of the managed game's logs at replay end.",
    "",
]
PLAYWRITE_UNMANAGED_MESSAGE = (
    "(No runtime.json found — playwrite replay was run against an unmanaged "
    "Godot process; see the IDE / console for the game's stdout.)"
)
SUPPORTED_EVENT_KEYS = frozenset({"wait_ms", "mouse_click", "key", "mouse_wheel", "pointer_path"})


def draft_playwrite_path(project_dir: Path, name: str) -> Path:
    safe_name = "".join(c for c in name if c.isalnum() or c in "-_")
    if not safe_name:
        raise ValueError("Playwrite name must contain at least one alphanumeric character.")
    return project_dir / ".godot_sight" / "playwrites" / f"{safe_name}.playwrite.yml"


def write_draft_playwrite(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf8")


def build_playwrite_document(name: str, capture_data: dict) -> dict:
    document = {
        "schema_version": SUPPORTED_SCHEMA_VERSION,
        "name": name,
        "scene": capture_data.get("scene", ""),
        "events": capture_data.get("events", []),
    }
    replay_environment = capture_data.get("replay_environment")
    if replay_environment:
        document["replay_environment"] = replay_environment
    warnings = capture_data.get("warnings") or []
    if warnings:
        document["warnings"] = warnings
    focus_gaps = capture_data.get("focus_gaps") or []
    if focus_gaps:
        document["focus_gaps"] = focus_gaps
    return document


def run_playwrite_capture_start(
    project_path: str,
    name: str,
    scene: str | None = None,
    host: str = "127.0.0.1",
    port: int = 8765,
    timeout_ms: int = 10000,
) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    params: dict[str, Any] = {"name": name}
    if scene:
        params["scene"] = scene

    response, error = call_bridge_method(host, port, "playwrite.capture.start", params, timeout_ms)
    if error:
        return capture_failure_envelope(project_dir, name, [error], command="playwrite-capture-start")
    if not response or response.get("status") != "success":
        return capture_failure_envelope(
            project_dir,
            name,
            (response or {}).get("errors")
            or [
                {
                    "category": "runtime_error",
                    "message": "Playwrite capture start failed.",
                    "suggested_next_action": "Ensure the game is running with the bridge enabled.",
                }
            ],
            command="playwrite-capture-start",
        )
    draft_playwrite_path(project_dir, name).unlink(missing_ok=True)

    return {
        "status": "success",
        "command": "playwrite-capture-start",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "playwrite_capture_result": {
                "status": "success",
                "name": name,
                "scene": scene or "",
                "capturing": bool((response.get("data") or {}).get("capturing", True)),
            },
        },
        "errors": [],
        "warnings": [],
        "evidence": {"draft_dir": str(project_dir / ".godot_sight" / "playwrites")},
    }


def run_playwrite_capture_stop(
    project_path: str,
    name: str,
    host: str = "127.0.0.1",
    port: int = 8765,
    timeout_ms: int = 10000,
) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    response, error = call_bridge_method(host, port, "playwrite.capture.stop", {"name": name}, timeout_ms)
    if error:
        recovered = recover_shutdown_capture(project_dir, name, wait_ms=timeout_ms)
        if recovered:
            return recovered
        return capture_failure_envelope(project_dir, name, [error])
    if not response or response.get("status") != "success":
        bridge_errors = (response or {}).get("errors") or []
        return capture_failure_envelope(
            project_dir,
            name,
            bridge_errors
            or [
                {
                    "category": "runtime_error",
                    "message": "Playwrite capture stop failed.",
                    "suggested_next_action": "Run playwrite capture start before stop.",
                }
            ],
        )

    capture_data = response.get("data", {}) or {}
    document = build_playwrite_document(name, capture_data)
    draft_path = draft_playwrite_path(project_dir, name)
    write_draft_playwrite(draft_path, document)

    return capture_success_envelope(project_dir, name, draft_path, document)


def recover_shutdown_capture(project_dir: Path, name: str, *, wait_ms: int = 0) -> dict | None:
    deadline = time.monotonic() + max(wait_ms, 0) / 1000
    while True:
        recovered = _read_shutdown_capture(project_dir, name)
        if recovered or time.monotonic() >= deadline:
            return recovered
        time.sleep(0.1)


def _read_shutdown_capture(project_dir: Path, name: str) -> dict | None:
    draft_path = draft_playwrite_path(project_dir, name)
    if not draft_path.exists():
        return None
    try:
        document = parse_playwrite(draft_path)
    except (OSError, ValueError, yaml.YAMLError):
        return None
    if document.get("name") != name:
        return None
    return capture_success_envelope(
        project_dir,
        name,
        draft_path,
        document,
        recovered_from_shutdown=True,
    )


def capture_success_envelope(
    project_dir: Path,
    name: str,
    draft_path: Path,
    document: dict,
    *,
    recovered_from_shutdown: bool = False,
) -> dict:
    events = document.get("events", [])
    warnings = document.get("warnings", [])
    result = {
        "status": "success",
        "name": name,
        "scene": document.get("scene", ""),
        "draft_path": str(draft_path),
        "events_captured": len(events),
        "warnings": warnings,
        "focus_gaps": document.get("focus_gaps", []),
    }
    if recovered_from_shutdown:
        result["recovered_from_shutdown"] = True
    return {
        "status": "success",
        "command": "playwrite-capture-stop",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "playwrite_capture_result": result,
        },
        "errors": [],
        "warnings": warnings,
        "evidence": {
            "draft_path": str(draft_path),
            "draft_dir": str(draft_path.parent),
        },
    }


def capture_failure_envelope(
    project_dir: Path,
    name: str,
    errors: list[dict],
    *,
    command: str = "playwrite-capture-stop",
) -> dict:
    normalized_errors = []
    for err in errors:
        if isinstance(err, dict):
            normalized_errors.append(err)
        else:
            normalized_errors.append({"category": "runtime_error", "message": str(err)})
    return {
        "status": "failed",
        "command": command,
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "playwrite_capture_result": {
                "status": "failed",
                "name": name,
                "draft_path": None,
                "events_captured": 0,
            },
        },
        "errors": normalized_errors,
        "warnings": [],
        "evidence": {"draft_dir": str(project_dir / ".godot_sight" / "playwrites")},
    }


def parse_playwrite(path: str | Path) -> dict:
    playwrite_file = Path(path)
    loaded = yaml.safe_load(playwrite_file.read_text(encoding="utf8"))
    if not isinstance(loaded, dict):
        raise ValueError("Playwrite YAML must be an object.")
    validate_playwrite_schema(loaded)
    if not isinstance(loaded.get("events"), list):
        raise ValueError("Playwrite `events` must be a list.")
    return loaded


def validate_playwrite_schema(playwrite: dict) -> None:
    schema_version = playwrite.get("schema_version")
    if schema_version is None:
        raise ValueError("Playwrite is missing `schema_version`.")
    if str(schema_version) != SUPPORTED_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported playwrite schema_version {schema_version!r}; "
            f"expected {SUPPORTED_SCHEMA_VERSION!r}."
        )
    for key in ("name", "scene", "events"):
        if key not in playwrite:
            raise ValueError(f"Playwrite is missing `{key}`.")


def normalize_events(events: list[Any]) -> list[dict]:
    normalized: list[dict] = []
    for index, event in enumerate(events):
        if not isinstance(event, dict) or len(event) != 1:
            raise ValueError(f"Unsupported replay event at index {index}: {event!r}")
        kind = next(iter(event.keys()))
        if kind not in SUPPORTED_EVENT_KEYS:
            raise ValueError(f"Unsupported replay event at index {index}: {kind!r}")
        normalized.append(event)
    return normalized


def replay_bridge_timeout_ms(events: list[dict], speed_multiplier: float, requested_timeout_ms: int) -> int:
    total_wait_ms = 0
    for event in events:
        if "wait_ms" not in event:
            continue
        try:
            total_wait_ms += max(int(event["wait_ms"]), 0)
        except (TypeError, ValueError):
            continue
    scaled_wait_ms = int(float(total_wait_ms) / max(float(speed_multiplier), 0.01))
    return max(int(requested_timeout_ms), scaled_wait_ms + 10000)


def run_playwrite_promote(
    project_path: str,
    playwrite_file: str,
    verified_run: str,
    output: str | None = None,
    name: str | None = None,
    assert_node_exists: list[str] | None = None,
    assert_node_visible: list[str] | None = None,
    assert_text_contains: list[list[str]] | None = None,
    assert_position_changed: list[str] | None = None,
    screenshots: list[str] | None = None,
) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    playwrite_path = Path(playwrite_file).expanduser().resolve()
    verified_run_path = Path(verified_run).expanduser().resolve()

    try:
        playwrite = parse_playwrite(playwrite_path)
        verified_result = _read_verified_replay_result(verified_run_path)
        _validate_verified_replay(playwrite, verified_result)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        return promotion_failure_envelope(project_dir, Path(playwrite_file).stem, str(exc))

    wrapper_name = name or f"{playwrite['name']}_wrapper"
    output_path = (
        Path(output).expanduser().resolve()
        if output
        else project_dir / "playtests" / f"{wrapper_name}.yml"
    )
    checkpoints = _checkpoint_steps(
        assert_node_exists=assert_node_exists or [],
        assert_node_visible=assert_node_visible or [],
        assert_text_contains=assert_text_contains or [],
        assert_position_changed=assert_position_changed or [],
        screenshots=screenshots or [],
    )
    if not checkpoints:
        return promotion_failure_envelope(
            project_dir,
            playwrite["name"],
            "Playwrite promotion requires at least one Evidence Checkpoint.",
        )

    playwrite_reference = _portable_relative_path(playwrite_path, output_path.parent)
    wrapper = {
        "name": wrapper_name,
        "scene": playwrite["scene"],
        "timeout_ms": 10000,
        "promotion": {"source_playwrite": playwrite_reference},
        "steps": [
            {"playwrite_replay": {"file": playwrite_reference}},
            *checkpoints,
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(yaml.safe_dump(wrapper, sort_keys=False), encoding="utf8")

    result = {
        "status": "success",
        "playwrite": playwrite["name"],
        "wrapper_path": str(output_path),
        "verified_run": str(verified_run_path),
        "source_playwrite": str(playwrite_path),
        "checkpoints": len(checkpoints),
    }
    return {
        "status": "success",
        "command": "playwrite-promote",
        "duration_ms": 0,
        "data": {"project": {"path": str(project_dir)}, "playwrite_promotion_result": result},
        "errors": [],
        "warnings": [],
        "evidence": {"wrapper_file": str(output_path), "verified_run": str(verified_run_path)},
    }


def _read_verified_replay_result(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf8"))
    result = payload.get("playwrite_result")
    if not isinstance(result, dict):
        raise ValueError("Verified run must be a playwrite replay result.json.")
    return result


def _validate_verified_replay(playwrite: dict, verified_result: dict) -> None:
    if verified_result.get("status") != "success":
        raise ValueError("Verified run must have playwrite_result.status == success.")
    if verified_result.get("playwrite") != playwrite.get("name"):
        raise ValueError("Verified run playwrite name does not match the source playwrite.")


def _checkpoint_steps(
    *,
    assert_node_exists: list[str],
    assert_node_visible: list[str],
    assert_text_contains: list[list[str]],
    assert_position_changed: list[str],
    screenshots: list[str],
) -> list[dict]:
    steps: list[dict] = []
    steps.extend({"assert_node_exists": {"path": path}} for path in assert_node_exists)
    steps.extend({"assert_node_visible": {"path": path}} for path in assert_node_visible)
    steps.extend(
        {"assert_text_contains": {"path": path, "text": text}}
        for path, text in assert_text_contains
    )
    steps.extend(
        {
            "assert_position_changed": {
                "path": path,
                "within_ms": 1000,
                "min_delta": 1.0,
            }
        }
        for path in assert_position_changed
    )
    steps.extend({"screenshot": {"name": name}} for name in screenshots)
    return steps


def _portable_relative_path(target: Path, start: Path) -> str:
    return os.path.relpath(target, start=start).replace("\\", "/")


def promotion_failure_envelope(project_dir: Path, playwrite_name: str, message: str) -> dict:
    return {
        "status": "failed",
        "command": "playwrite-promote",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "playwrite_promotion_result": {
                "status": "failed",
                "playwrite": playwrite_name,
                "wrapper_path": None,
                "checkpoints": 0,
            },
        },
        "errors": [
            {
                "category": "promotion_error",
                "message": message,
                "suggested_next_action": "Provide a successful replay result and at least one Evidence Checkpoint.",
            }
        ],
        "warnings": [],
        "evidence": {},
    }


def run_playwrite_replay(
    project_path: str,
    playwrite_file: str,
    host: str = "127.0.0.1",
    port: int = 8765,
    timeout_ms: int = 10000,
    *,
    strict_compatibility: bool = False,
    speed_multiplier: float | None = None,
    stop_managed_runtime: bool = True,
) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    try:
        playwrite = parse_playwrite(playwrite_file)
        events = normalize_events(playwrite["events"])
    except ValueError as exc:
        return failure_envelope(
            project_dir=project_dir,
            playwrite_name=Path(playwrite_file).stem,
            scene="",
            errors=[
                {
                    "category": "parse_error",
                    "message": str(exc),
                    "suggested_next_action": "Fix the playwrite file schema and event kinds.",
                }
            ],
        )

    run_dir = project_dir / ".godot_sight" / "runs" / new_run_id()
    run_dir.mkdir(parents=True, exist_ok=True)

    result = {
        "status": "success",
        "playwrite": playwrite["name"],
        "scene": playwrite["scene"],
        "events_replayed": 0,
        "report_path": str(run_dir / "report.md"),
        "speed_multiplier": resolve_speed_multiplier(playwrite, speed_multiplier),
        "replay_compatibility": {},
        "replay_contamination": {"detected": False, "event_count": 0},
    }
    errors: list[dict] = []
    warnings: list[str] = []

    runtime_response, runtime_error = call_bridge_method(
        host,
        port,
        "playwrite.runtime.get",
        {},
        timeout_ms,
    )
    if runtime_error:
        result["status"] = "failed"
        errors.append(runtime_error)
        return _finalize_playwrite_replay(
            run_dir, project_dir, result, errors, warnings,
        )
    if not runtime_response or runtime_response.get("status") != "success":
        result["status"] = "failed"
        errors.extend(
            (runtime_response or {}).get("errors")
            or [
                {
                    "category": "runtime_error",
                    "message": "Failed to read playwrite runtime environment.",
                    "suggested_next_action": "Ensure the bridge addon is running in the game.",
                }
            ]
        )
        return _finalize_playwrite_replay(
            run_dir, project_dir, result, errors, warnings,
        )

    runtime_data = runtime_response.get("data", {}) or {}
    plan = plan_playwrite_replay(
        playwrite,
        events,
        runtime_data,
        strict_compatibility=strict_compatibility,
        speed_multiplier=speed_multiplier,
    )
    result["replay_compatibility"] = plan["replay_compatibility"]
    result["speed_multiplier"] = plan["speed_multiplier"]
    warnings.extend(plan["warnings"])

    if not plan["should_replay"]:
        result["status"] = "failed"
        errors.extend(plan["errors"])
        return _finalize_playwrite_replay(
            run_dir, project_dir, result, errors, warnings,
        )

    payload = {
        "events": plan["events"],
        "replay_environment": plan["replay_environment"],
        "speed_multiplier": plan["speed_multiplier"],
    }
    replay_timeout_ms = replay_bridge_timeout_ms(plan["events"], plan["speed_multiplier"], timeout_ms)

    response, error = call_bridge_method(
        host,
        port,
        "playwrite.replay",
        payload,
        replay_timeout_ms,
    )
    if error:
        result["status"] = "failed"
        errors.append(error)
    elif not response or response.get("status") != "success":
        result["status"] = "failed"
        bridge_errors = (response or {}).get("errors") or []
        if bridge_errors:
            errors.extend(bridge_errors)
        else:
            errors.append(
                {
                    "category": "runtime_error",
                    "message": "Playwrite replay failed.",
                    "suggested_next_action": "Inspect the replay report and bridge logs.",
                }
            )
    else:
        data = response.get("data", {}) or {}
        result["events_replayed"] = int(data.get("events_replayed", len(plan["events"])))
        contamination = contamination_from_bridge(data)
        result["replay_contamination"] = contamination
        warnings.extend(contamination_warnings(contamination))

    logs_text = None
    if stop_managed_runtime:
        logs_text = _stop_managed_runtime_after_replay(project_dir, result, warnings)

    return _finalize_playwrite_replay(
        run_dir, project_dir, result, errors, warnings, logs_text=logs_text,
    )


def _stop_managed_runtime_after_replay(project_dir: Path, result: dict, warnings: list[str]) -> str | None:
    runtime_state = read_runtime_state(str(project_dir))
    process = (runtime_state.get("data") or {}).get("process") or {}
    if runtime_state.get("status") != "success" or not process.get("running"):
        return None
    logs_text = capture_runtime_logs_tail(
        project_dir,
        header=PLAYWRITE_LOG_HEADER,
        unmanaged_message=PLAYWRITE_UNMANAGED_MESSAGE,
    )
    stop_response = stop_project(str(project_dir))
    if stop_response.get("status") == "success":
        result["managed_runtime_stopped"] = True
    else:
        result["managed_runtime_stopped"] = False
        stop_errors = stop_response.get("errors") or []
        if stop_errors:
            warnings.append(f"Replay finished but managed runtime stop failed: {stop_errors[0].get('message', 'unknown error')}")
        else:
            warnings.append("Replay finished but managed runtime stop failed.")
    return logs_text


def _finalize_playwrite_replay(
    run_dir: Path,
    project_dir: Path,
    result: dict,
    errors: list[dict],
    warnings: list[str],
    logs_text: str | None = None,
) -> dict:
    write_replay_report(Path(result["report_path"]), project_dir, result, errors, warnings)
    _write_playwrite_artifacts(run_dir, project_dir, result, errors, logs_text=logs_text)
    return {
        "status": result["status"],
        "command": "playwrite-replay",
        "duration_ms": 0,
        "data": {"project": {"path": str(project_dir)}, "playwrite_result": result},
        "errors": errors,
        "warnings": warnings,
        "evidence": {
            "run_dir": str(run_dir),
            "report_file": result["report_path"],
            "result_file": str(run_dir / "result.json"),
            "logs_file": str(run_dir / "logs.txt"),
        },
    }


def failure_envelope(
    *,
    project_dir: Path,
    playwrite_name: str,
    scene: str,
    errors: list[dict],
) -> dict:
    run_dir = project_dir / ".godot_sight" / "runs" / new_run_id()
    run_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "status": "failed",
        "playwrite": playwrite_name,
        "scene": scene,
        "events_replayed": 0,
        "report_path": str(run_dir / "report.md"),
    }
    write_replay_report(Path(result["report_path"]), project_dir, result, errors)
    _write_playwrite_artifacts(run_dir, project_dir, result, errors)
    return {
        "status": "failed",
        "command": "playwrite-replay",
        "duration_ms": 0,
        "data": {"project": {"path": str(project_dir)}, "playwrite_result": result},
        "errors": errors,
        "warnings": [],
        "evidence": {
            "run_dir": str(run_dir),
            "report_file": result["report_path"],
            "result_file": str(run_dir / "result.json"),
            "logs_file": str(run_dir / "logs.txt"),
        },
    }


def _write_playwrite_artifacts(
    run_dir: Path,
    project_dir: Path,
    result: dict,
    errors: list[dict],
    logs_text: str | None = None,
) -> None:
    write_run_artifacts(
        run_dir,
        project_dir,
        result_payload_key="playwrite_result",
        result=result,
        errors=errors,
        log_header=PLAYWRITE_LOG_HEADER,
        unmanaged_message=PLAYWRITE_UNMANAGED_MESSAGE,
        logs_text=logs_text,
    )


def write_replay_report(
    report_path: Path,
    project_dir: Path,
    result: dict,
    errors: list[dict],
    warnings: list[str] | None = None,
) -> None:
    failure_message = errors[0]["message"] if errors else "No failure."
    summary = f"Playwrite `{result['playwrite']}` replayed {result.get('events_replayed', 0)} event(s)."
    compatibility = result.get("replay_compatibility") or {}
    if compatibility.get("coordinate_scaling_applied"):
        summary += " Coordinate scaling was applied for viewport mismatch."
    contamination = result.get("replay_contamination") or {}
    if contamination.get("detected"):
        summary += f" Replay contamination: {contamination.get('event_count', 0)} event(s)."
    if warnings:
        summary += f" Warnings: {'; '.join(warnings)}."
    write_command_report(
        report_path,
        project_dir,
        command="playwrite-replay",
        status=result["status"],
        scene=result.get("scene", ""),
        summary=summary,
        failure_message=failure_message,
        success_action="No action needed.",
        failure_action="Fix the playwrite file or bridge replay errors and rerun.",
    )
