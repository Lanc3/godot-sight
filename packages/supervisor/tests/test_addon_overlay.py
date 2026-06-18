from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BRIDGE = (
    ROOT
    / "packages"
    / "godot-addon"
    / "addons"
    / "godot_sight_bridge"
    / "godot_sight_bridge.gd"
)


def read_bridge() -> str:
    return BRIDGE.read_text(encoding="utf8")


def test_bridge_builds_capture_overlay_canvas_layer() -> None:
    source = read_bridge()

    assert "func _build_overlay()" in source
    assert "_build_overlay()" in source.split("func _build_overlay()")[0]
    assert "CanvasLayer.new()" in source
    assert "add_child(_overlay_layer)" in source


def test_overlay_uses_two_phase_status_wording() -> None:
    source = read_bridge()

    assert "bridge online - waiting for capture" in source
    assert "capture ready - capturing input" in source
    assert "func _overlay_show_bridge_online()" in source
    assert "func _overlay_show_capture_ready()" in source


def test_overlay_feed_is_capped_with_running_total() -> None:
    source = read_bridge()

    assert "_OVERLAY_MAX_LINES" in source
    assert "_capture_input_total" in source
    assert "Inputs captured:" in source
    assert "_overlay_recent.size() > _OVERLAY_MAX_LINES" in source


def test_overlay_never_eats_input() -> None:
    source = read_bridge()

    assert "MOUSE_FILTER_IGNORE" in source


def test_overlay_excludes_waits_and_motion_from_feed() -> None:
    source = read_bridge()

    describe = source.split("func _describe_capture_event(")[1]
    describe_body = describe.split("\nfunc ")[0]

    assert "InputEventKey" in describe_body
    assert "InputEventMouseButton" in describe_body
    # Motion and waits are not meaningful inputs and must fall through to "".
    assert "InputEventMouseMotion" not in describe_body
    assert 'return ""' in describe_body


def test_screenshot_capture_suppresses_overlay() -> None:
    source = read_bridge()

    screenshot = source.split("func _capture_screenshot()")[1]
    screenshot_body = screenshot.split("\nfunc ")[0]

    assert "_overlay_layer.visible = false" in screenshot_body
    # The overlay must be hidden against a real engine-driven frame rather than
    # RenderingServer.force_draw(), which freezes rendering when called from the
    # bridge poll loop. Awaiting frame_post_draw keeps the overlay healthy.
    assert "await RenderingServer.frame_post_draw" in screenshot_body
    assert "RenderingServer.force_draw" not in screenshot_body
    assert "_overlay_layer.visible = true" in screenshot_body


def test_screenshot_request_is_awaited_in_handler() -> None:
    source = read_bridge()

    handler = source.split("func _handle_request(")[1]
    handler_body = handler.split("\nfunc ")[0]

    # The screenshot branch suspends on frame_post_draw, so the handler must
    # await it and only disconnect the peer after the response has been sent.
    assert "await _capture_screenshot()" in handler_body
    assert "peer.disconnect_from_host()" in handler_body


def test_playwrite_replay_waits_yield_to_engine_frames() -> None:
    source = read_bridge()

    handler = source.split("func _handle_request(")[1]
    handler_body = handler.split("\nfunc ")[0]
    replay = source.split("func _playwrite_replay(")[1]
    replay_body = replay.split("\nfunc ")[0]

    assert "await _playwrite_replay(" in handler_body
    assert "await get_tree().create_timer" in replay_body
    assert "while Time.get_ticks_msec() < deadline_ms" not in replay_body


def test_playwrite_replay_syncs_pointer_before_mouse_events() -> None:
    source = read_bridge()

    assert "func _sync_replay_mouse_position(" in source

    click = source.split("func _replay_mouse_click(")[1]
    click_body = click.split("\nfunc ")[0]
    wheel = source.split("func _replay_mouse_wheel(")[1]
    wheel_body = wheel.split("\nfunc ")[0]

    assert "_sync_replay_mouse_position(Vector2(x_pos, y_pos))" in click_body
    assert "_sync_replay_mouse_position(wheel_event.position)" in wheel_body
    assert "get_viewport().warp_mouse(position)" in source
    assert "_expect_replay_mouse_motion(position)" in source


def test_replay_contamination_ignores_expected_injected_events() -> None:
    source = read_bridge()

    assert "_replay_expected_inputs" in source
    assert "func _input_event_signature(" in source
    assert "func _consume_expected_replay_input(" in source

    inject = source.split("func _inject_replay_input_event(")[1]
    inject_body = inject.split("\nfunc ")[0]
    input_handler = source.split("func _input(event: InputEvent)")[1]
    input_body = input_handler.split("\nfunc ")[0]

    assert "_replay_expected_inputs.append(_input_event_signature(event))" in inject_body
    assert "_consume_expected_replay_input(event)" in input_body
    assert "_replay_contamination_count += 1" in input_body


def test_capture_shutdown_persists_recoverable_draft() -> None:
    source = read_bridge()

    exit_tree = source.split("func _exit_tree()")[1]
    exit_body = exit_tree.split("\nfunc ")[0]

    assert "_save_capture_shutdown_draft()" in exit_body
    assert "func _save_capture_shutdown_draft()" in source
    assert "ProjectSettings.globalize_path(\"res://.godot_sight/playwrites\")" in source
    assert "FileAccess.open" in source
    assert "JSON.stringify(_capture_playwrite_document())" in source
    assert 'JSON.stringify(_capture_playwrite_document(), "\\t")' not in source


def test_bridge_exposes_telemetry_api_and_methods() -> None:
    source = read_bridge()
    handler = source.split("func _handle_request(")[1]
    handler_body = handler.split("\nfunc ")[0]

    assert "func event(" in source
    assert "func metric(" in source
    assert "func state(" in source
    assert "func _telemetry_trace(" in source
    assert '"telemetry.get"' in handler_body
    assert '"telemetry.clear"' in handler_body
    assert '"telemetry.export"' in handler_body
    assert '"sight.telemetry_trace.v1"' in source
