from godot_sight_supervisor.playwrite_replay_plan import (
    plan_playwrite_replay,
    scale_replay_events,
    viewports_match,
)


def test_viewports_match_detects_difference() -> None:
    assert viewports_match((1280.0, 720.0), (1920.0, 1080.0)) is False
    assert viewports_match((1280.0, 720.0), (1280.0, 720.0)) is True


def test_scale_replay_events_scales_mouse_click() -> None:
    events = [{"mouse_click": {"x": 640.0, "y": 360.0, "button": "left", "pressed": True}}]
    scaled = scale_replay_events(
        events,
        captured_viewport=(1280.0, 720.0),
        runtime_viewport=(1920.0, 1080.0),
    )
    click = scaled[0]["mouse_click"]
    assert click["x"] == 960.0
    assert click["y"] == 540.0


def test_plan_strict_compatibility_blocks_replay() -> None:
    playwrite = {
        "replay_environment": {"viewport": {"width": 1280, "height": 720}},
        "speed_multiplier": 1.0,
    }
    runtime_data = {"replay_environment": {"viewport": {"width": 640, "height": 480}}}
    plan = plan_playwrite_replay(
        playwrite,
        [{"wait_ms": 10}],
        runtime_data,
        strict_compatibility=True,
    )
    assert plan["should_replay"] is False
    assert plan["errors"]
