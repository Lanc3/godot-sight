from __future__ import annotations

import base64
import json
import time
from pathlib import Path
from typing import Any

import yaml

from .bridge import call_bridge_method
from .playwrite import run_playwrite_replay
from .run_artifacts import capture_runtime_logs_tail, new_run_id, write_command_report, write_run_artifacts

PLAYTEST_LOG_HEADER = [
    "# Godot Sight playtest log",
    "#",
    "# Playtests do not produce their own process logs; they talk to a",
    "# running Godot process via the localhost bridge. This file is a",
    "# tail snapshot of the managed game's logs at playtest end (or a",
    "# header-only file if no managed process was recorded).",
    "",
]
PLAYTEST_UNMANAGED_MESSAGE = (
    "(No runtime.json found — playtest was run against an unmanaged "
    "Godot process; see the IDE / console for the game's stdout.)"
)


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
    playtest_path = Path(playtest_file).expanduser().resolve()
    playtest = parse_playtest(playtest_path)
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
    context = {"position_baselines": {}}
    for index, step in enumerate(playtest["steps"]):
        if int((time.perf_counter() - started) * 1000) > timeout_ms:
            result["status"] = "timeout"
            result["failed_step"] = failed_step(index, "timeout", "Playtest timed out.")
            errors.append({"category": "timeout", "message": "Playtest timed out."})
            break

        step_result = run_step(
            step,
            index=index,
            project_dir=project_dir,
            playtest_dir=playtest_path.parent,
            run_dir=run_dir,
            host=host,
            port=port,
            timeout_ms=timeout_ms,
            context=context,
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
    write_run_artifacts(
        run_dir,
        project_dir,
        result_payload_key="playtest_result",
        result=result,
        errors=errors,
        log_header=PLAYTEST_LOG_HEADER,
        unmanaged_message=PLAYTEST_UNMANAGED_MESSAGE,
    )


def _capture_runtime_logs_tail(project_dir: Path, max_lines: int = 200) -> str:
    return capture_runtime_logs_tail(
        project_dir,
        header=PLAYTEST_LOG_HEADER,
        unmanaged_message=PLAYTEST_UNMANAGED_MESSAGE,
        max_lines=max_lines,
    )


def run_step(
    step: dict,
    *,
    index: int,
    project_dir: Path,
    playtest_dir: Path,
    run_dir: Path,
    host: str,
    port: int,
    timeout_ms: int,
    context: dict | None = None,
) -> dict:
    context = context if context is not None else {"position_baselines": {}}
    if "wait_ms" in step:
        wait_ms = max(int(step["wait_ms"]), 0)
        time.sleep(min(wait_ms, timeout_ms) / 1000)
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

    if "playwrite_replay" in step:
        return run_playwrite_replay_step(
            step,
            project_dir=project_dir,
            playtest_dir=playtest_dir,
            host=host,
            port=port,
            timeout_ms=timeout_ms,
        )

    if "assert_node_exists" in step:
        path = step["assert_node_exists"]["path"]
        response, error = call_bridge_method(host, port, "scene_tree.get", {}, timeout_ms)
        if error or not response or response.get("status") != "success":
            return {"kind": "assert_node_exists", "ok": False, "message": error["message"] if error else "Scene tree request failed."}
        root = response.get("data", {}).get("root")
        remember_position_baselines(root, context)
        exists = find_node(root, path)
        return {
            "kind": "assert_node_exists",
            "ok": exists,
            "path": path,
            "message": f"Node exists: {path}" if exists else f"Expected node to exist: {path}",
        }

    if "assert_node_visible" in step:
        return run_assert_node_visible_step(step, host=host, port=port, timeout_ms=timeout_ms, context=context)

    if "assert_text_contains" in step:
        return run_assert_text_contains_step(step, host=host, port=port, timeout_ms=timeout_ms, context=context)

    if "mouse_click" in step:
        return run_mouse_click_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "assert_position_changed" in step:
        return run_assert_position_changed_step(step, host=host, port=port, timeout_ms=timeout_ms, context=context)

    if "assert_event_count" in step:
        return run_assert_event_count_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "assert_event_sequence" in step:
        return run_assert_event_sequence_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "assert_metric_range" in step:
        return run_assert_metric_range_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "assert_state_entered" in step:
        return run_assert_state_entered_step(step, host=host, port=port, timeout_ms=timeout_ms)

    if "screenshot" in step:
        return run_screenshot_step(step, index=index, run_dir=run_dir, host=host, port=port, timeout_ms=timeout_ms)

    return {"kind": "unknown", "ok": False, "message": f"Unsupported playtest step: {step}"}


def run_playwrite_replay_step(
    step: dict,
    *,
    project_dir: Path,
    playtest_dir: Path,
    host: str,
    port: int,
    timeout_ms: int,
) -> dict:
    params = step["playwrite_replay"] or {}
    raw_file = params.get("file") if isinstance(params, dict) else None
    if not raw_file:
        return {"kind": "playwrite_replay", "ok": False, "message": "playwrite_replay requires a `file`."}
    playwrite_path = Path(str(raw_file))
    if not playwrite_path.is_absolute():
        playwrite_path = playtest_dir / playwrite_path

    response = run_playwrite_replay(
        project_path=str(project_dir),
        playwrite_file=str(playwrite_path),
        host=host,
        port=port,
        timeout_ms=timeout_ms,
        stop_managed_runtime=False,
    )
    result = response.get("data", {}).get("playwrite_result", {})
    ok = response.get("status") == "success" and result.get("status") == "success"
    return {
        "kind": "playwrite_replay",
        "ok": ok,
        "playwrite": result.get("playwrite"),
        "events_replayed": result.get("events_replayed", 0),
        "message": (
            f"Playwrite replay succeeded: {result.get('playwrite')}"
            if ok
            else (response.get("errors") or [{"message": "Playwrite replay failed."}])[0].get("message", "Playwrite replay failed.")
        ),
    }


def _fetch_node_snapshot(
    path: str,
    host: str,
    port: int,
    timeout_ms: int,
    context: dict | None = None,
) -> tuple[dict | None, dict | None]:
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
    remember_position_baselines(root, context)
    node = find_node_dict(root, path)
    if node is None:
        return None, {
            "category": "node_not_found",
            "message": f"Expected node to exist: {path}",
        }
    return node, None


def run_assert_node_visible_step(
    step: dict,
    *,
    host: str,
    port: int,
    timeout_ms: int,
    context: dict | None = None,
) -> dict:
    params = step["assert_node_visible"] or {}
    path = params.get("path") if isinstance(params, dict) else None
    if not path:
        return {"kind": "assert_node_visible", "ok": False, "message": "assert_node_visible requires a `path`."}
    node, err = _fetch_node_snapshot(path, host, port, timeout_ms, context)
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


def run_assert_text_contains_step(
    step: dict,
    *,
    host: str,
    port: int,
    timeout_ms: int,
    context: dict | None = None,
) -> dict:
    params = step["assert_text_contains"] or {}
    path = params.get("path") if isinstance(params, dict) else None
    needle = params.get("text") if isinstance(params, dict) else None
    if not path or needle is None:
        return {
            "kind": "assert_text_contains",
            "ok": False,
            "message": "assert_text_contains requires both `path` and `text`.",
        }
    node, err = _fetch_node_snapshot(path, host, port, timeout_ms, context)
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


def run_assert_position_changed_step(
    step: dict,
    *,
    host: str,
    port: int,
    timeout_ms: int,
    context: dict | None = None,
) -> dict:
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

    baseline = get_position_baseline(context, path, pos_key)
    initial, err = _fetch_node_snapshot(path, host, port, timeout_ms, context if baseline is not None else None)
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
    initial_position = baseline if baseline is not None else initial[pos_key]
    initial_x = float((initial_position or {}).get("x", 0.0))
    initial_y = float((initial_position or {}).get("y", 0.0))

    poll_interval_s = max(0.05, min(within_ms / 1000.0 / 10.0, 0.25))
    deadline = time.perf_counter() + (within_ms / 1000.0)

    while time.perf_counter() < deadline:
        time.sleep(poll_interval_s)
        latest, err = _fetch_node_snapshot(path, host, port, timeout_ms, context if baseline is not None else None)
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


def _fetch_telemetry_trace(host: str, port: int, timeout_ms: int) -> tuple[dict | None, dict | None]:
    response, error = call_bridge_method(host, port, "telemetry.get", {}, timeout_ms)
    if error or not response or response.get("status") != "success":
        return None, {
            "category": "bridge_error",
            "message": error["message"] if error else "Telemetry request failed.",
        }
    trace = response.get("data", {})
    if not isinstance(trace, dict):
        return None, {"category": "parse_error", "message": "Telemetry response must be an object."}
    for key in ("events", "metrics", "states"):
        if not isinstance(trace.get(key), list):
            return None, {"category": "parse_error", "message": f"Telemetry trace `{key}` must be a list."}
    return trace, None


def run_assert_event_count_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["assert_event_count"] or {}
    event_name = _named_param(params, "event", "name")
    if not event_name:
        return {"kind": "assert_event_count", "ok": False, "message": "assert_event_count requires `event`."}
    min_count = int(params.get("min", params.get("at_least", 1))) if isinstance(params, dict) else 1
    max_count = params.get("max") if isinstance(params, dict) else None
    exact_count = params.get("exact") if isinstance(params, dict) else None
    trace, err = _fetch_telemetry_trace(host, port, timeout_ms)
    if err is not None:
        return {"kind": "assert_event_count", "ok": False, "event": event_name, "message": err["message"]}
    matches = [item for item in trace.get("events", []) if item.get("name") == event_name]
    count = len(matches)
    if exact_count is not None:
        ok = count == int(exact_count)
        expectation = f"exactly {int(exact_count)}"
    else:
        ok = count >= min_count and (max_count is None or count <= int(max_count))
        expectation = f"between {min_count} and {max_count}" if max_count is not None else f"at least {min_count}"
    return {
        "kind": "assert_event_count",
        "ok": ok,
        "event": event_name,
        "count": count,
        "message": (
            f"Telemetry event {event_name!r} occurred {count} time(s)."
            if ok
            else f"Expected telemetry event {event_name!r} {expectation} time(s), got {count}."
        ),
    }


def run_assert_event_sequence_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["assert_event_sequence"] or {}
    expected = params.get("events") if isinstance(params, dict) else None
    if not isinstance(expected, list) or not expected:
        return {"kind": "assert_event_sequence", "ok": False, "message": "assert_event_sequence requires `events` list."}
    expected_names = [str(item) for item in expected]
    trace, err = _fetch_telemetry_trace(host, port, timeout_ms)
    if err is not None:
        return {"kind": "assert_event_sequence", "ok": False, "events": expected_names, "message": err["message"]}
    actual_names = [str(item.get("name", "")) for item in trace.get("events", [])]
    cursor = 0
    for actual in actual_names:
        if cursor < len(expected_names) and actual == expected_names[cursor]:
            cursor += 1
    ok = cursor == len(expected_names)
    return {
        "kind": "assert_event_sequence",
        "ok": ok,
        "events": expected_names,
        "observed_events": actual_names,
        "message": (
            f"Telemetry event sequence observed: {' -> '.join(expected_names)}"
            if ok
            else f"Expected telemetry event sequence {' -> '.join(expected_names)}, observed {actual_names}."
        ),
    }


def run_assert_metric_range_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["assert_metric_range"] or {}
    metric_name = _named_param(params, "metric", "name")
    if not metric_name:
        return {"kind": "assert_metric_range", "ok": False, "message": "assert_metric_range requires `metric`."}
    minimum = params.get("min") if isinstance(params, dict) else None
    maximum = params.get("max") if isinstance(params, dict) else None
    trace, err = _fetch_telemetry_trace(host, port, timeout_ms)
    if err is not None:
        return {"kind": "assert_metric_range", "ok": False, "metric": metric_name, "message": err["message"]}
    values = [
        float(item.get("value"))
        for item in trace.get("metrics", [])
        if item.get("name") == metric_name and _is_number(item.get("value"))
    ]
    in_range = [
        value
        for value in values
        if (minimum is None or value >= float(minimum)) and (maximum is None or value <= float(maximum))
    ]
    ok = bool(in_range)
    return {
        "kind": "assert_metric_range",
        "ok": ok,
        "metric": metric_name,
        "values": values,
        "min": minimum,
        "max": maximum,
        "message": (
            f"Telemetry metric {metric_name!r} entered requested range with value {in_range[0]:.3f}."
            if ok
            else f"Expected telemetry metric {metric_name!r} in range min={minimum} max={maximum}, got {values}."
        ),
    }


def run_assert_state_entered_step(step: dict, *, host: str, port: int, timeout_ms: int) -> dict:
    params = step["assert_state_entered"] or {}
    state_name = _named_param(params, "state", "name")
    expected_value = params.get("value") if isinstance(params, dict) else None
    if not state_name:
        return {"kind": "assert_state_entered", "ok": False, "message": "assert_state_entered requires `state`."}
    trace, err = _fetch_telemetry_trace(host, port, timeout_ms)
    if err is not None:
        return {"kind": "assert_state_entered", "ok": False, "state": state_name, "message": err["message"]}
    matches = [
        item
        for item in trace.get("states", [])
        if item.get("name") == state_name
        and (expected_value is None or str(item.get("value")) == str(expected_value))
    ]
    ok = bool(matches)
    return {
        "kind": "assert_state_entered",
        "ok": ok,
        "state": state_name,
        "value": expected_value,
        "message": (
            f"Telemetry state {state_name!r} entered value {matches[0].get('value')!r}."
            if ok
            else f"Expected telemetry state {state_name!r} to enter {expected_value!r}."
        ),
    }


def _named_param(params: Any, *names: str) -> str | None:
    if not isinstance(params, dict):
        return None
    for name in names:
        value = params.get(name)
        if value is not None and str(value) != "":
            return str(value)
    return None


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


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


def remember_position_baselines(node: Any, context: dict | None) -> None:
    if context is None or not isinstance(node, dict):
        return
    baselines = context.setdefault("position_baselines", {})
    path = node.get("path")
    if isinstance(path, str) and path:
        for key in ("position", "global_position"):
            value = node.get(key)
            if isinstance(value, dict):
                baselines.setdefault(
                    (path, key),
                    {"x": float(value.get("x", 0.0)), "y": float(value.get("y", 0.0))},
                )
    for child in node.get("children", []) or []:
        remember_position_baselines(child, context)


def get_position_baseline(context: dict | None, path: str, pos_key: str) -> dict | None:
    if context is None:
        return None
    baseline = context.get("position_baselines", {}).get((path, pos_key))
    return dict(baseline) if isinstance(baseline, dict) else None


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

    write_command_report(
        report_path,
        project_dir,
        command="playtest",
        status=result["status"],
        scene=result["scene"],
        summary=f"Playtest `{result['playtest']}` ran {result['steps_run']} step(s).",
        failure_message=result["failed_step"]["message"] if result["failed_step"] else "No failure.",
        success_action="No action needed.",
        failure_action="Fix the failed gameplay assertion and rerun the playtest.",
        evidence_lines=evidence_lines,
    )
