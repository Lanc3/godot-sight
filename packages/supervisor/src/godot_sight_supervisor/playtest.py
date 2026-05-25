from __future__ import annotations

import base64
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml

from .bridge import call_bridge_method


def parse_playtest(path: str | Path) -> dict:
    playtest_file = Path(path)
    loaded = yaml.safe_load(playtest_file.read_text(encoding="utf8"))
    if not isinstance(loaded, dict):
        raise ValueError("Playtest YAML must be an object.")
    for key in ("name", "scene", "steps"):
        if key not in loaded:
            raise ValueError(f"Playtest is missing `{key}`.")
    if not isinstance(loaded["steps"], list):
        raise ValueError("Playtest `steps` must be a list.")
    return loaded


def run_playtest(
    project_path: str,
    playtest_file: str,
    host: str = "127.0.0.1",
    port: int = 8765,
    timeout_ms: int = 10000,
) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    playtest = parse_playtest(playtest_file)
    run_dir = project_dir / ".godot_sight" / "runs" / new_run_id()
    run_dir.mkdir(parents=True, exist_ok=True)

    result = {
        "status": "success",
        "playtest": playtest["name"],
        "scene": playtest["scene"],
        "steps_run": 0,
        "failed_step": None,
        "assertions": [],
        "screenshots": [],
        "logs": [],
        "report_path": str(run_dir / "report.md"),
    }

    errors = []
    started = time.perf_counter()
    for index, step in enumerate(playtest["steps"]):
        if int((time.perf_counter() - started) * 1000) > timeout_ms:
            result["status"] = "timeout"
            result["failed_step"] = failed_step(index, "timeout", "Playtest timed out.")
            errors.append({"category": "timeout", "message": "Playtest timed out."})
            break

        step_result = run_step(
            step,
            index=index,
            run_dir=run_dir,
            host=host,
            port=port,
            timeout_ms=timeout_ms,
        )
        result["steps_run"] += 1
        if step_result["kind"].startswith("assert_"):
            result["assertions"].append(step_result)
        if step_result["kind"] == "screenshot" and step_result.get("path"):
            result["screenshots"].append(step_result["path"])
        if not step_result["ok"]:
            result["status"] = "failed"
            result["failed_step"] = failed_step(index, step_result["kind"], step_result["message"])
            errors.append(
                {
                    "category": "assertion_failure",
                    "message": step_result["message"],
                    "suggested_next_action": "Inspect the playtest report and scene tree evidence.",
                }
            )
            break

    write_report(Path(result["report_path"]), project_dir, result)
    _write_playtest_artifacts(run_dir, project_dir, result, errors)
    return {
        "status": result["status"],
        "command": "playtest",
        "duration_ms": 0,
        "data": {"project": {"path": str(project_dir)}, "playtest_result": result},
        "errors": errors,
        "warnings": [],
        "evidence": {
            "run_dir": str(run_dir),
            "report_file": result["report_path"],
            "result_file": str(run_dir / "result.json"),
            "logs_file": str(run_dir / "logs.txt"),
        },
    }


def _write_playtest_artifacts(
    run_dir: Path,
    project_dir: Path,
    result: dict,
    errors: list[dict],
) -> None:
    """Write ``result.json`` + ``logs.txt`` so the run dir matches verify's shape.

    ``godot_sight_latest_report`` returns ``result_json_path`` and ``logs_path``
    only when both files exist in the run dir. Verify writes them; playtest
    historically did not, so latest_report returned ``null`` for those fields
    on the most recent playtest run. We now mirror the verify run-dir layout:

    - ``result.json``: full playtest result envelope (assertions, screenshots,
      failed_step, steps_run, etc.) — directly usable by tooling that wants
      structured evidence without re-running the playtest.
    - ``logs.txt``: header + tail of the managed Godot process's logs (looked
      up via ``runtime.json``) so the playtest run dir is self-contained.
      Falls back to a header-only file if no managed process is recorded.
    """
    payload = {
        "playtest_result": result,
        "errors": errors,
    }
    (run_dir / "result.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str),
        encoding="utf8",
    )
    (run_dir / "logs.txt").write_text(
        _capture_runtime_logs_tail(project_dir),
        encoding="utf8",
    )


def _capture_runtime_logs_tail(project_dir: Path, max_lines: int = 200) -> str:
    """Snapshot the tail of the managed Godot process's logs.

    Playtests do not produce their own process logs (they communicate with an
    already-running Godot process via the localhost bridge). To make the
    playtest run directory self-contained for ``latest_report`` consumers, we
    copy the tail of the managed game's ``logs.txt`` (located via
    ``runtime.json``) into the playtest run dir.
    """
    header = [
        "# Godot Sight playtest log",
        "#",
        "# Playtests do not produce their own process logs; they talk to a",
        "# running Godot process via the localhost bridge. This file is a",
        "# tail snapshot of the managed game's logs at playtest end (or a",
        "# header-only file if no managed process was recorded).",
        "",
    ]
    state_file = project_dir / ".godot_sight" / "runtime.json"
    if not state_file.exists():
        header.append(
            "(No runtime.json found — playtest was run against an unmanaged "
            "Godot process; see the IDE / console for the game's stdout.)"
        )
        return "\n".join(header) + "\n"
    try:
        state = json.loads(state_file.read_text(encoding="utf8"))
    except (OSError, json.JSONDecodeError) as exc:
        header.append(f"(Failed to read runtime.json: {exc})")
        return "\n".join(header) + "\n"
    logs_path = state.get("logs_path")
    if not logs_path:
        header.append("(runtime.json has no logs_path field)")
        return "\n".join(header) + "\n"
    source = Path(logs_path)
    if not source.exists():
        header.append(f"(logs file not found: {source})")
        return "\n".join(header) + "\n"
    try:
        lines = source.read_text(encoding="utf8", errors="replace").splitlines()
    except OSError as exc:
        header.append(f"(Failed to read managed logs at {source}: {exc})")
        return "\n".join(header) + "\n"
    tail = lines[-max_lines:]
    header.append(f"# Source: {source}")
    header.append(f"# Lines: {len(tail)} (tail of {len(lines)})")
    header.append("")
    return "\n".join(header + tail) + "\n"


def run_step(
    step: dict,
    *,
    index: int,
    run_dir: Path,
    host: str,
    port: int,
    timeout_ms: int,
) -> dict:
    if "wait_ms" in step:
        time.sleep(min(int(step["wait_ms"]) / 1000, 0.01))
        return {"kind": "wait_ms", "ok": True, "message": "wait complete"}

    if "input_action" in step:
        params = step["input_action"]
        response, error = call_bridge_method(
            host,
            port,
            "input.action",
            {"action": params["action"], "duration_ms": int(params.get("duration_ms", 100))},
            timeout_ms,
        )
        if error or not response or response.get("status") != "success":
            return {"kind": "input_action", "ok": False, "message": error["message"] if error else "Input action failed."}
        return {"kind": "input_action", "ok": True, "message": "input action sent"}

    if "assert_node_exists" in step:
        path = step["assert_node_exists"]["path"]
        response, error = call_bridge_method(host, port, "scene_tree.get", {}, timeout_ms)
        if error or not response or response.get("status") != "success":
            return {"kind": "assert_node_exists", "ok": False, "message": error["message"] if error else "Scene tree request failed."}
        root = response.get("data", {}).get("root")
        exists = find_node(root, path)
        return {
            "kind": "assert_node_exists",
            "ok": exists,
            "path": path,
            "message": f"Node exists: {path}" if exists else f"Expected node to exist: {path}",
        }

    if "assert_node_visible" in step:
        return run_assert_node_visible_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "assert_text_contains" in step:
        return run_assert_text_contains_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "mouse_click" in step:
        return run_mouse_click_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "assert_position_changed" in step:
        return run_assert_position_changed_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "screenshot" in step:
        return run_screenshot_step(step, index=index, run_dir=run_dir, host=host, port=port, timeout_ms=timeout_ms)

    return {"kind": "unknown", "ok": False, "message": f"Unsupported playtest step: {step}"}


def _fetch_node_snapshot(path: str, host: str, port: int, timeout_ms: int) -> tuple[dict | None, dict | None]:
    """Look up a node by exact path in the live scene tree.

    Returns (node_dict, error_dict). On success node_dict is populated; on
    failure error_dict is populated with `category` and `message`.
    """
    response, error = call_bridge_method(host, port, "scene_tree.get", {}, timeout_ms)
    if error or not response or response.get("status") != "success":
        return None, {
            "category": "bridge_error",
            "message": error["message"] if error else "Scene tree request failed.",
        }
    root = response.get("data", {}).get("root")
    node = find_node_dict(root, path)
    if node is None:
        return None, {
            "category": "node_not_found",
            "message": f"Expected node to exist: {path}",
        }
    return node, None


def run_assert_node_visible_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["assert_node_visible"] or {}
    path = params.get("path") if isinstance(params, dict) else None
    if not path:
        return {"kind": "assert_node_visible", "ok": False, "message": "assert_node_visible requires a `path`."}
    node, err = _fetch_node_snapshot(path, host, port, timeout_ms)
    if err is not None:
        return {"kind": "assert_node_visible", "ok": False, "path": path, "message": err["message"]}
    if "visible_in_tree" not in node and "visible" not in node:
        return {
            "kind": "assert_node_visible",
            "ok": False,
            "path": path,
            "message": (
                f"Node {path} is not a CanvasItem; visibility is undefined. "
                "assert_node_visible only applies to Control / Node2D / CanvasItem subclasses."
            ),
        }
    is_visible = bool(node.get("visible_in_tree", node.get("visible", False)))
    return {
        "kind": "assert_node_visible",
        "ok": is_visible,
        "path": path,
        "message": (
            f"Node visible_in_tree: {path}"
            if is_visible
            else f"Expected node to be visible_in_tree: {path}"
        ),
    }


def run_assert_text_contains_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["assert_text_contains"] or {}
    path = params.get("path") if isinstance(params, dict) else None
    needle = params.get("text") if isinstance(params, dict) else None
    if not path or needle is None:
        return {
            "kind": "assert_text_contains",
            "ok": False,
            "message": "assert_text_contains requires both `path` and `text`.",
        }
    node, err = _fetch_node_snapshot(path, host, port, timeout_ms)
    if err is not None:
        return {"kind": "assert_text_contains", "ok": False, "path": path, "message": err["message"]}
    if "text" not in node:
        return {
            "kind": "assert_text_contains",
            "ok": False,
            "path": path,
            "message": (
                f"Node {path} has no `text` property; assert_text_contains only applies to "
                "Label / Button / LineEdit / TextEdit / RichTextLabel and subclasses."
            ),
        }
    actual = str(node.get("text", ""))
    contains = str(needle) in actual
    return {
        "kind": "assert_text_contains",
        "ok": contains,
        "path": path,
        "expected_substring": str(needle),
        "actual_text": actual,
        "message": (
            f"Text contains substring at {path}: {needle!r} found in {actual!r}"
            if contains
            else f"Expected {needle!r} in text at {path}, got {actual!r}"
        ),
    }


def run_mouse_click_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["mouse_click"] or {}
    if not isinstance(params, dict):
        return {"kind": "mouse_click", "ok": False, "message": "mouse_click requires an object with `x` and `y`."}
    try:
        x_pos = float(params.get("x"))
        y_pos = float(params.get("y"))
    except (TypeError, ValueError):
        return {"kind": "mouse_click", "ok": False, "message": "mouse_click `x` and `y` must be numeric."}
    button = str(params.get("button", "left")).lower()
    if button not in {"left", "right", "middle"}:
        return {
            "kind": "mouse_click",
            "ok": False,
            "message": f"mouse_click `button` must be one of left/right/middle (got {button!r}).",
        }
    response, error = call_bridge_method(
        host,
        port,
        "input.mouse_click",
        {"x": x_pos, "y": y_pos, "button": button},
        timeout_ms,
    )
    if error or not response or response.get("status") != "success":
        return {
            "kind": "mouse_click",
            "ok": False,
            "message": error["message"] if error else "Mouse click failed.",
        }
    return {
        "kind": "mouse_click",
        "ok": True,
        "x": x_pos,
        "y": y_pos,
        "button": button,
        "message": f"mouse_click ({button}) at ({x_pos:.1f}, {y_pos:.1f}) accepted",
    }


def run_assert_position_changed_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["assert_position_changed"] or {}
    path = params.get("path") if isinstance(params, dict) else None
    if not path:
        return {
            "kind": "assert_position_changed",
            "ok": False,
            "message": "assert_position_changed requires a `path`.",
        }
    within_ms = int(params.get("within_ms", 1000)) if isinstance(params, dict) else 1000
    min_delta = float(params.get("min_delta", 1.0)) if isinstance(params, dict) else 1.0
    use_global = bool(params.get("global", False)) if isinstance(params, dict) else False
    pos_key = "global_position" if use_global else "position"

    initial, err = _fetch_node_snapshot(path, host, port, timeout_ms)
    if err is not None:
        return {"kind": "assert_position_changed", "ok": False, "path": path, "message": err["message"]}
    if pos_key not in initial:
        return {
            "kind": "assert_position_changed",
            "ok": False,
            "path": path,
            "message": (
                f"Node {path} has no `{pos_key}` property; assert_position_changed only applies to "
                "Node2D / Control subclasses."
            ),
        }
    initial_x = float((initial[pos_key] or {}).get("x", 0.0))
    initial_y = float((initial[pos_key] or {}).get("y", 0.0))

    poll_interval_s = max(0.05, min(within_ms / 1000.0 / 10.0, 0.25))
    deadline = time.perf_counter() + (within_ms / 1000.0)

    while time.perf_counter() < deadline:
        time.sleep(poll_interval_s)
        latest, err = _fetch_node_snapshot(path, host, port, timeout_ms)
        if err is not None:
            return {
                "kind": "assert_position_changed",
                "ok": False,
                "path": path,
                "initial_position": {"x": initial_x, "y": initial_y},
                "message": err["message"],
            }
        if pos_key not in latest:
            continue
        latest_x = float((latest[pos_key] or {}).get("x", 0.0))
        latest_y = float((latest[pos_key] or {}).get("y", 0.0))
        delta = ((latest_x - initial_x) ** 2 + (latest_y - initial_y) ** 2) ** 0.5
        if delta >= min_delta:
            return {
                "kind": "assert_position_changed",
                "ok": True,
                "path": path,
                "initial_position": {"x": initial_x, "y": initial_y},
                "final_position": {"x": latest_x, "y": latest_y},
                "delta": delta,
                "message": (
                    f"Position of {path} changed by {delta:.2f} "
                    f"({initial_x:.1f},{initial_y:.1f}) -> ({latest_x:.1f},{latest_y:.1f})"
                ),
            }

    return {
        "kind": "assert_position_changed",
        "ok": False,
        "path": path,
        "initial_position": {"x": initial_x, "y": initial_y},
        "message": (
            f"Position of {path} did not change by at least {min_delta} units "
            f"within {within_ms}ms (starting at {initial_x:.1f},{initial_y:.1f})."
        ),
    }


def find_node_dict(node: Any, path: str) -> dict | None:
    if not isinstance(node, dict):
        return None
    if node.get("path") == path:
        return node
    for child in node.get("children", []) or []:
        result = find_node_dict(child, path)
        if result is not None:
            return result
    return None


def run_screenshot_step(
    step: dict,
    *,
    index: int,
    run_dir: Path,
    host: str,
    port: int,
    timeout_ms: int,
) -> dict:
    params = step.get("screenshot") or {}
    response, error = call_bridge_method(host, port, "screenshot.capture", {}, timeout_ms)
    if error or not response or response.get("status") != "success":
        message = (
            error["message"]
            if error
            else (response or {}).get("errors", [{"message": "Screenshot capture failed."}])[0].get("message", "Screenshot capture failed.")
        )
        return {"kind": "screenshot", "ok": False, "message": message}

    data = response.get("data", {}) or {}
    try:
        image_bytes = base64.b64decode(data["image_base64"], validate=True)
    except (KeyError, ValueError, TypeError) as exc:
        return {
            "kind": "screenshot",
            "ok": False,
            "message": f"Screenshot response did not include valid base64 image data: {exc}",
        }

    raw_name = params.get("name") if isinstance(params, dict) else None
    safe_name = "".join(c for c in str(raw_name or "") if c.isalnum() or c in "-_")
    if not safe_name:
        safe_name = f"step_{index}"

    screenshot_dir = run_dir / "screenshots"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    image_path = screenshot_dir / f"{index:03d}_{safe_name}.png"
    image_path.write_bytes(image_bytes)

    return {
        "kind": "screenshot",
        "ok": True,
        "path": str(image_path),
        "name": safe_name,
        "mime_type": data.get("mime_type", "image/png"),
        "width": data.get("width"),
        "height": data.get("height"),
        "bytes": len(image_bytes),
        "message": f"screenshot saved to {image_path}",
    }


def find_node(node: Any, path: str) -> bool:
    if not isinstance(node, dict):
        return False
    if node.get("path") == path:
        return True
    return any(find_node(child, path) for child in node.get("children", []))


def failed_step(index: int, assertion: str, message: str) -> dict:
    return {"index": index, "assertion": assertion, "message": message}


def write_report(report_path: Path, project_dir: Path, result: dict) -> None:
    evidence_lines = [f"Report path: {report_path}"]
    screenshots = result.get("screenshots") or []
    if screenshots:
        evidence_lines.append(f"Screenshots ({len(screenshots)}):")
        for shot in screenshots:
            evidence_lines.append(f"- {shot}")
    else:
        evidence_lines.append("Screenshots: none")

    report_path.write_text(
        "\n".join(
            [
                "# Godot Sight Failure Report",
                "",
                f"Status: {result['status']}",
                "Command: playtest",
                f"Run ID: {report_path.parent.name}",
                f"Project: {project_dir}",
                f"Scene: {result['scene']}",
                "",
                "## Summary",
                f"Playtest `{result['playtest']}` ran {result['steps_run']} step(s).",
                "",
                "## Failure",
                result["failed_step"]["message"] if result["failed_step"] else "No failure.",
                "",
                "## Evidence",
                *evidence_lines,
                "",
                "## Likely Causes",
                "See failed_step and assertions in the JSON response.",
                "",
                "## Suggested Next Actions",
                "Fix the failed gameplay assertion and rerun the playtest." if result["failed_step"] else "No action needed.",
                "",
                "## Raw Paths",
                str(report_path.parent),
                "",
            ]
        ),
        encoding="utf8",
    )


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
