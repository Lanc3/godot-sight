from __future__ import annotations

import copy
from typing import Any

COORDINATE_EVENT_KEYS = frozenset({"mouse_click", "mouse_wheel", "pointer_path"})


def _viewport_size(environment: dict | None) -> tuple[float, float] | None:
    if not environment:
        return None
    viewport = environment.get("viewport")
    if not isinstance(viewport, dict):
        return None
    width = viewport.get("width")
    height = viewport.get("height")
    if width is None or height is None:
        return None
    try:
        return float(width), float(height)
    except (TypeError, ValueError):
        return None


def viewports_match(captured: tuple[float, float] | None, runtime: tuple[float, float] | None) -> bool | None:
    if captured is None or runtime is None:
        return None
    return captured == runtime


def scale_coordinate(value: float, captured_size: float, runtime_size: float) -> float:
    if captured_size <= 0:
        return value
    return value * (runtime_size / captured_size)


def scale_replay_events(
    events: list[dict],
    *,
    captured_viewport: tuple[float, float],
    runtime_viewport: tuple[float, float],
) -> list[dict]:
    captured_width, captured_height = captured_viewport
    runtime_width, runtime_height = runtime_viewport
    scaled: list[dict] = []
    for event in events:
        scaled_event = copy.deepcopy(event)
        kind = next(iter(scaled_event.keys()))
        if kind not in COORDINATE_EVENT_KEYS:
            scaled.append(scaled_event)
            continue
        payload = scaled_event[kind]
        if not isinstance(payload, dict):
            scaled.append(scaled_event)
            continue
        if "x" in payload:
            payload["x"] = scale_coordinate(float(payload["x"]), captured_width, runtime_width)
        if "y" in payload:
            payload["y"] = scale_coordinate(float(payload["y"]), captured_height, runtime_height)
        if kind == "pointer_path" and "points" in payload and isinstance(payload["points"], list):
            for point in payload["points"]:
                if isinstance(point, dict):
                    if "x" in point:
                        point["x"] = scale_coordinate(float(point["x"]), captured_width, runtime_width)
                    if "y" in point:
                        point["y"] = scale_coordinate(float(point["y"]), captured_height, runtime_height)
        scaled.append(scaled_event)
    return scaled


def resolve_speed_multiplier(playwrite: dict, cli_multiplier: float | None) -> float:
    if cli_multiplier is not None:
        return max(float(cli_multiplier), 0.01)
    return max(float(playwrite.get("speed_multiplier", 1.0)), 0.01)


def plan_playwrite_replay(
    playwrite: dict,
    events: list[dict],
    runtime_data: dict,
    *,
    strict_compatibility: bool = False,
    speed_multiplier: float | None = None,
) -> dict[str, Any]:
    captured_env = playwrite.get("replay_environment") or {}
    runtime_env = runtime_data.get("replay_environment") or {}
    captured_viewport = _viewport_size(captured_env)
    runtime_viewport = _viewport_size(runtime_env)
    viewport_match = viewports_match(captured_viewport, runtime_viewport)

    warnings: list[str] = []
    coordinate_scaling_applied = False
    replay_events = events

    if captured_viewport and runtime_viewport and viewport_match is False:
        replay_events = scale_replay_events(
            events,
            captured_viewport=captured_viewport,
            runtime_viewport=runtime_viewport,
        )
        coordinate_scaling_applied = True
        warnings.append(
            "Replay viewport mismatch: captured "
            f"{int(captured_viewport[0])}x{int(captured_viewport[1])} vs runtime "
            f"{int(runtime_viewport[0])}x{int(runtime_viewport[1])}; coordinate events were scaled."
        )

    compatibility = {
        "viewport_match": viewport_match,
        "coordinate_scaling_applied": coordinate_scaling_applied,
        "captured_viewport": (
            {"width": captured_viewport[0], "height": captured_viewport[1]}
            if captured_viewport
            else None
        ),
        "runtime_viewport": (
            {"width": runtime_viewport[0], "height": runtime_viewport[1]}
            if runtime_viewport
            else None
        ),
    }

    errors: list[dict] = []
    if strict_compatibility and viewport_match is False:
        errors.append(
            {
                "category": "compatibility_error",
                "message": "Replay compatibility check failed: viewport does not match captured environment.",
                "suggested_next_action": (
                    "Run replay at the captured viewport size or omit --strict-compatibility."
                ),
            }
        )

    resolved_speed = resolve_speed_multiplier(playwrite, speed_multiplier)
    return {
        "events": replay_events,
        "replay_environment": captured_env,
        "speed_multiplier": resolved_speed,
        "replay_compatibility": compatibility,
        "warnings": warnings,
        "errors": errors,
        "should_replay": not errors,
    }


def contamination_from_bridge(data: dict) -> dict:
    contamination = data.get("contamination") or {}
    if not isinstance(contamination, dict):
        contamination = {}
    detected = bool(contamination.get("detected", False))
    event_count = int(contamination.get("event_count", 0))
    return {"detected": detected, "event_count": event_count}


def contamination_warnings(contamination: dict) -> list[str]:
    if contamination.get("detected"):
        count = contamination.get("event_count", 0)
        return [f"Replay contamination detected: {count} unexpected input event(s) during replay."]
    return []
