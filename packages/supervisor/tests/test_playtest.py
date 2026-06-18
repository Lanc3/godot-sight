import json
import socket
import threading
from pathlib import Path

from godot_sight_supervisor.cli import main
from godot_sight_supervisor.playtest import parse_playtest


ROOT = Path(__file__).resolve().parents[3]
PLAYTEST_PROJECT = ROOT / "packages" / "examples" / "playtest_project"
SMOKE = PLAYTEST_PROJECT / "playtests" / "smoke.yml"
FAILING = PLAYTEST_PROJECT / "playtests" / "failing_inventory.yml"
SCREENSHOT_SMOKE = PLAYTEST_PROJECT / "playtests" / "screenshot_smoke.yml"
VISIBILITY_SMOKE = PLAYTEST_PROJECT / "playtests" / "visibility_smoke.yml"
TEXT_SMOKE = PLAYTEST_PROJECT / "playtests" / "text_smoke.yml"
MOUSE_CLICK_SMOKE = PLAYTEST_PROJECT / "playtests" / "mouse_click_smoke.yml"
POSITION_SMOKE = PLAYTEST_PROJECT / "playtests" / "position_smoke.yml"
WRAPPER_PLAYWRITE_SMOKE = PLAYTEST_PROJECT / "playtests" / "wrapper_playwrite_smoke.yml"

# 1x1 transparent PNG (67 bytes). Embedded so the mock bridge can return real
# PNG bytes the supervisor will decode and write to disk.
TINY_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAA"
    "DUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def start_playtest_bridge(include_inventory: bool = True) -> tuple[int, threading.Thread]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(10)
    port = server.getsockname()[1]
    stop_after = 3

    def scene_tree() -> dict:
        children = [{"name": "Player", "type": "Node2D", "path": "/root/Main/Player", "children": []}]
        if include_inventory:
            children.append({"name": "Inventory", "type": "Control", "path": "/root/Main/Inventory", "children": []})
        return {"name": "Main", "type": "Node2D", "path": "/root/Main", "children": children}

    def serve() -> None:
        for _ in range(stop_after):
            connection, _ = server.accept()
            with connection:
                handshake = {
                    "type": "hello",
                    "protocol_version": "1",
                    "project_name": "Playtest Fixture Project",
                    "godot_version": "4.3",
                    "current_scene": "res://main.tscn",
                }
                connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                request = json.loads(connection.recv(4096).decode("utf8"))
                response = {
                    "id": request["id"],
                    "status": "success",
                    "data": {"root": scene_tree()} if request["method"] == "scene_tree.get" else request["params"],
                    "errors": [],
                }
                connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        server.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, thread


def test_yaml_parser_validates_playtest() -> None:
    playtest = parse_playtest(SMOKE)

    assert playtest["name"] == "smoke_main_menu"
    assert playtest["scene"] == "res://main.tscn"
    assert len(playtest["steps"]) >= 2


def test_wrapper_playwrite_fixture_references_playwrite_without_inline_events() -> None:
    raw_wrapper = WRAPPER_PLAYWRITE_SMOKE.read_text(encoding="utf8")
    playtest = parse_playtest(WRAPPER_PLAYWRITE_SMOKE)
    reference = playtest["steps"][0]["playwrite_replay"]["file"]

    assert playtest["name"] == "wrapper_playwrite_smoke"
    assert playtest["promotion"]["source_playwrite"] == "../playwrites/keyboard_mouse_replay.playwrite.yml"
    assert reference == "../playwrites/keyboard_mouse_replay.playwrite.yml"
    assert "\\" not in reference
    assert ":" not in reference
    assert "events:" not in raw_wrapper
    assert any("assert_node_exists" in step or "screenshot" in step for step in playtest["steps"][1:])


def test_passing_playtest_succeeds(monkeypatch) -> None:
    port, thread = start_playtest_bridge()

    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success"
    assert result["status"] == "success"
    assert result["failed_step"] is None
    assert Path(result["report_path"]).exists()

    # Playtest run dir must also contain result.json + logs.txt so that
    # `godot_sight_latest_report` returns non-null paths for those fields.
    run_dir = Path(result["report_path"]).parent
    result_json = run_dir / "result.json"
    logs_txt = run_dir / "logs.txt"
    assert result_json.exists(), "playtest should write result.json next to report.md"
    assert logs_txt.exists(), "playtest should write logs.txt next to report.md"

    parsed = json.loads(result_json.read_text(encoding="utf8"))
    assert "playtest_result" in parsed
    assert parsed["playtest_result"]["status"] == "success"
    assert parsed["playtest_result"]["steps_run"] >= 1

    log_text = logs_txt.read_text(encoding="utf8")
    assert "Godot Sight playtest log" in log_text

    assert response["evidence"]["result_file"] == str(result_json)
    assert response["evidence"]["logs_file"] == str(logs_txt)


def test_failing_assertion_reports_failed_step(monkeypatch) -> None:
    port, thread = start_playtest_bridge(include_inventory=False)

    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(FAILING), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    result = response["data"]["playtest_result"]
    assert response["status"] == "failed"
    assert result["failed_step"]["index"] == 1
    assert result["failed_step"]["assertion"] == "assert_node_exists"
    assert "Inventory" in result["failed_step"]["message"]


def start_screenshot_bridge(
    max_requests: int = 5,
    *,
    screenshot_status: str = "success",
    screenshot_payload: dict | None = None,
) -> tuple[int, threading.Thread]:
    """Mock bridge that responds to screenshot.capture and scene_tree.get."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(10)
    port = server.getsockname()[1]

    default_payload = {
        "image_base64": TINY_PNG_BASE64,
        "mime_type": "image/png",
        "width": 1,
        "height": 1,
    }
    if screenshot_payload is None:
        screenshot_payload = default_payload

    def serve() -> None:
        try:
            for _ in range(max_requests):
                try:
                    connection, _ = server.accept()
                except OSError:
                    return
                with connection:
                    handshake = {
                        "type": "hello",
                        "protocol_version": "1",
                        "project_name": "Screenshot Fixture",
                        "godot_version": "4.6",
                        "current_scene": "res://main.tscn",
                    }
                    connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                    raw = connection.recv(4096)
                    if not raw:
                        continue
                    request = json.loads(raw.decode("utf8"))
                    method = request.get("method", "")
                    if method == "screenshot.capture":
                        response = {
                            "id": request["id"],
                            "status": screenshot_status,
                            "data": screenshot_payload if screenshot_status == "success" else {},
                            "errors": []
                            if screenshot_status == "success"
                            else [{"category": "runtime_error", "message": "Mock screenshot failure."}],
                        }
                    elif method == "scene_tree.get":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {
                                "root": {
                                    "name": "Main",
                                    "type": "Node2D",
                                    "path": "/root/Main",
                                    "children": [],
                                }
                            },
                            "errors": [],
                        }
                    else:
                        response = {"id": request["id"], "status": "success", "data": {}, "errors": []}
                    connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        finally:
            try:
                server.close()
            except OSError:
                pass

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, thread


def test_screenshot_step_saves_png_and_appends_path(monkeypatch) -> None:
    port, thread = start_screenshot_bridge(max_requests=5)

    _, response = run_cli(
        [
            "playtest",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(SCREENSHOT_SMOKE),
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success", result
    assert result["status"] == "success"
    assert result["failed_step"] is None

    assert len(result["screenshots"]) == 2, (
        f"expected 2 screenshots, got {result['screenshots']}"
    )

    for shot_path_str in result["screenshots"]:
        shot_path = Path(shot_path_str)
        assert shot_path.exists(), f"PNG should exist at {shot_path}"
        assert shot_path.suffix == ".png"
        assert shot_path.stat().st_size > 0, "PNG should not be empty"

    first_name = Path(result["screenshots"][0]).name
    second_name = Path(result["screenshots"][1]).name
    assert "opening" in first_name, f"first PNG name should reflect step name, got {first_name}"
    assert "after_assert" in second_name, f"second PNG name should reflect step name, got {second_name}"
    assert first_name.startswith("001_"), f"PNG should be index-prefixed for sort order, got {first_name}"
    assert second_name.startswith("003_"), f"PNG should be index-prefixed for sort order, got {second_name}"

    report_text = Path(result["report_path"]).read_text(encoding="utf8")
    assert "Screenshots (2)" in report_text
    assert first_name in report_text
    assert second_name in report_text


def test_screenshot_step_fails_loudly_when_bridge_errors(monkeypatch) -> None:
    port, thread = start_screenshot_bridge(max_requests=5, screenshot_status="failed")

    _, response = run_cli(
        [
            "playtest",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(SCREENSHOT_SMOKE),
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "failed", result
    assert result["failed_step"] is not None
    assert result["failed_step"]["assertion"] == "screenshot"
    assert result["failed_step"]["index"] == 1
    assert result["screenshots"] == [], "no screenshots should be recorded on bridge error"
    assert any(
        err.get("category") == "assertion_failure" for err in response.get("errors", [])
    ), f"expected an assertion_failure error, got {response.get('errors')}"


# ---------------------------------------------------------------------------
# Flexible mock bridge for the v0.9.0 extended step kinds.
#
# A `start_flexible_bridge(scene_tree_provider, max_requests=10)` returns a port
# bound to a fresh socket plus a daemon thread that handles up to `max_requests`
# connections, each responding to one method call. The `scene_tree_provider` is
# a callable that returns the current scene tree dict — call counters can be
# incremented inside the callable for stateful tests (e.g. position_changed).
# ---------------------------------------------------------------------------


def start_flexible_bridge(
    scene_tree_provider,
    *,
    max_requests: int = 10,
    method_handlers: dict | None = None,
) -> tuple[int, threading.Thread]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(20)
    port = server.getsockname()[1]
    handlers = method_handlers or {}

    def serve() -> None:
        try:
            for _ in range(max_requests):
                try:
                    connection, _ = server.accept()
                except OSError:
                    return
                with connection:
                    handshake = {
                        "type": "hello",
                        "protocol_version": "1",
                        "project_name": "Flexible Fixture",
                        "godot_version": "4.6",
                        "current_scene": "res://main.tscn",
                    }
                    connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                    raw = connection.recv(8192)
                    if not raw:
                        continue
                    request = json.loads(raw.decode("utf8"))
                    method = request.get("method", "")
                    if method == "scene_tree.get":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {"root": scene_tree_provider()},
                            "errors": [],
                        }
                    elif method in handlers:
                        result = handlers[method](request)
                        response = {
                            "id": request["id"],
                            "status": result.get("status", "success"),
                            "data": result.get("data", {}),
                            "errors": result.get("errors", []),
                        }
                    else:
                        response = {
                            "id": request["id"],
                            "status": "unsupported",
                            "data": {},
                            "errors": [
                                {
                                    "category": "runtime_error",
                                    "message": f"Mock bridge does not handle method {method!r}.",
                                }
                            ],
                        }
                    connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        finally:
            try:
                server.close()
            except OSError:
                pass

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, thread


def _node(
    name: str,
    type_: str,
    path: str,
    *,
    children: list | None = None,
    visible: bool | None = None,
    visible_in_tree: bool | None = None,
    text: str | None = None,
    position: tuple[float, float] | None = None,
    global_position: tuple[float, float] | None = None,
) -> dict:
    node: dict = {"name": name, "type": type_, "path": path, "children": children or []}
    if visible is not None:
        node["visible"] = visible
    if visible_in_tree is not None:
        node["visible_in_tree"] = visible_in_tree
    if text is not None:
        node["text"] = text
    if position is not None:
        node["position"] = {"x": position[0], "y": position[1]}
    if global_position is not None:
        node["global_position"] = {"x": global_position[0], "y": global_position[1]}
    return node


# ----- assert_node_visible -------------------------------------------------


def test_assert_node_visible_passes_when_visible(monkeypatch) -> None:
    def tree() -> dict:
        return _node(
            "Main",
            "Node2D",
            "/root/Main",
            children=[_node("HUD", "Control", "/root/Main/HUD", visible=True, visible_in_tree=True)],
        )

    port, thread = start_flexible_bridge(tree)
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(VISIBILITY_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success", result
    assert result["status"] == "success"
    assert result["assertions"][0]["kind"] == "assert_node_visible"
    assert result["assertions"][0]["ok"] is True


def test_assert_node_visible_fails_when_hidden(monkeypatch) -> None:
    def tree() -> dict:
        return _node(
            "Main",
            "Node2D",
            "/root/Main",
            children=[_node("HUD", "Control", "/root/Main/HUD", visible=True, visible_in_tree=False)],
        )

    port, thread = start_flexible_bridge(tree)
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(VISIBILITY_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "failed", result
    assert result["failed_step"]["assertion"] == "assert_node_visible"
    assert "/root/Main/HUD" in result["failed_step"]["message"]


# ----- assert_text_contains ------------------------------------------------


def test_assert_text_contains_passes_when_substring_present(monkeypatch) -> None:
    def tree() -> dict:
        return _node(
            "Main",
            "Node2D",
            "/root/Main",
            children=[
                _node(
                    "HUD",
                    "Control",
                    "/root/Main/HUD",
                    children=[_node("Label", "Label", "/root/Main/HUD/Label", text="Start Game", visible=True, visible_in_tree=True)],
                )
            ],
        )

    port, thread = start_flexible_bridge(tree)
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(TEXT_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success", result
    assert result["assertions"][0]["kind"] == "assert_text_contains"
    assert result["assertions"][0]["ok"] is True
    assert result["assertions"][0]["actual_text"] == "Start Game"


def test_assert_text_contains_fails_when_substring_missing(monkeypatch) -> None:
    def tree() -> dict:
        return _node(
            "Main",
            "Node2D",
            "/root/Main",
            children=[
                _node(
                    "HUD",
                    "Control",
                    "/root/Main/HUD",
                    children=[_node("Label", "Label", "/root/Main/HUD/Label", text="Continue", visible=True, visible_in_tree=True)],
                )
            ],
        )

    port, thread = start_flexible_bridge(tree)
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(TEXT_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "failed", result
    assert result["failed_step"]["assertion"] == "assert_text_contains"
    assert "Start" in result["failed_step"]["message"]


# ----- mouse_click ---------------------------------------------------------


def test_mouse_click_passes_when_bridge_accepts(monkeypatch) -> None:
    captured: list[dict] = []

    def handle_mouse_click(request: dict) -> dict:
        params = request.get("params", {})
        captured.append(params)
        return {"status": "success", "data": {**params, "accepted": True}}

    def tree() -> dict:
        return _node("Main", "Node2D", "/root/Main")

    port, thread = start_flexible_bridge(
        tree, method_handlers={"input.mouse_click": handle_mouse_click}, max_requests=5
    )
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(MOUSE_CLICK_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success", result
    assert captured == [{"x": 100.0, "y": 200.0, "button": "left"}], captured


def test_mouse_click_fails_when_bridge_rejects(monkeypatch) -> None:
    def handle_mouse_click(request: dict) -> dict:
        return {
            "status": "failed",
            "errors": [{"category": "runtime_error", "message": "Mock click rejected."}],
        }

    def tree() -> dict:
        return _node("Main", "Node2D", "/root/Main")

    port, thread = start_flexible_bridge(
        tree, method_handlers={"input.mouse_click": handle_mouse_click}, max_requests=5
    )
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(MOUSE_CLICK_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "failed", result
    assert result["failed_step"]["assertion"] == "mouse_click"


# ----- assert_position_changed --------------------------------------------


def test_assert_position_changed_passes_when_position_moves(monkeypatch) -> None:
    state = {"call_count": 0}

    def tree() -> dict:
        state["call_count"] += 1
        # First call: initial snapshot at (0, 0). Subsequent calls: moved.
        if state["call_count"] == 1:
            return _node(
                "Main",
                "Node2D",
                "/root/Main",
                children=[_node("Player", "Node2D", "/root/Main/Player", position=(0.0, 0.0))],
            )
        return _node(
            "Main",
            "Node2D",
            "/root/Main",
            children=[_node("Player", "Node2D", "/root/Main/Player", position=(50.0, 30.0))],
        )

    port, thread = start_flexible_bridge(tree, max_requests=15)
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(POSITION_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=3)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success", result
    assertion = result["assertions"][0]
    assert assertion["kind"] == "assert_position_changed"
    assert assertion["ok"] is True
    assert assertion["delta"] > 1.0
    assert assertion["initial_position"] == {"x": 0.0, "y": 0.0}
    assert assertion["final_position"] == {"x": 50.0, "y": 30.0}


def test_assert_position_changed_uses_first_seen_position_baseline(monkeypatch, tmp_path) -> None:
    playtest_file = tmp_path / "input_then_position.yml"
    playtest_file.write_text(
        """
name: input_then_position
scene: res://main.tscn
steps:
  - assert_node_exists:
      path: /root/Main
  - input_action:
      action: ui_accept
      duration_ms: 100
  - assert_position_changed:
      path: /root/Main/Player
      within_ms: 1000
""".strip(),
        encoding="utf8",
    )
    state = {"moved": False}

    def tree() -> dict:
        x_pos = 50.0 if state["moved"] else 0.0
        return _node(
            "Main",
            "Node2D",
            "/root/Main",
            children=[_node("Player", "Node2D", "/root/Main/Player", position=(x_pos, 0.0))],
        )

    def handle_input(request: dict) -> dict:
        state["moved"] = True
        return {"status": "success", "data": {**request.get("params", {}), "accepted": True}}

    port, thread = start_flexible_bridge(
        tree,
        method_handlers={"input.action": handle_input},
        max_requests=10,
    )
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(playtest_file), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=3)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success", result
    assertion = result["assertions"][1]
    assert assertion["kind"] == "assert_position_changed"
    assert assertion["initial_position"] == {"x": 0.0, "y": 0.0}
    assert assertion["final_position"] == {"x": 50.0, "y": 0.0}


def test_assert_position_changed_fails_when_position_stays_still(monkeypatch) -> None:
    def tree() -> dict:
        return _node(
            "Main",
            "Node2D",
            "/root/Main",
            children=[_node("Player", "Node2D", "/root/Main/Player", position=(10.0, 10.0))],
        )

    port, thread = start_flexible_bridge(tree, max_requests=20)
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(POSITION_SMOKE), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=3)

    result = response["data"]["playtest_result"]
    assert response["status"] == "failed", result
    assert result["failed_step"]["assertion"] == "assert_position_changed"
    assert "did not change" in result["failed_step"]["message"]


# ----- telemetry assertions ------------------------------------------------


def test_telemetry_assertions_pass_against_runtime_trace(monkeypatch, tmp_path: Path) -> None:
    playtest_file = tmp_path / "telemetry_assertions.yml"
    playtest_file.write_text(
        """
name: telemetry_assertions
scene: res://main.tscn
steps:
  - assert_event_count:
      event: dash_started
      min: 1
  - assert_event_sequence:
      events:
        - dash_started
        - momentum_debt_added
        - debt_repayment_started
  - assert_metric_range:
      metric: dash_debt
      min: 10
      max: 50
  - assert_state_entered:
      state: combat_phase
      value: repayment_window
""".strip(),
        encoding="utf8",
    )
    trace = {
        "schema_version": "sight.telemetry_trace.v1",
        "run_id": "trace-1",
        "events": [
            {"t_ms": 10, "name": "dash_started", "payload": {}},
            {"t_ms": 20, "name": "momentum_debt_added", "payload": {}},
            {"t_ms": 30, "name": "debt_repayment_started", "payload": {}},
        ],
        "metrics": [{"t_ms": 20, "name": "dash_debt", "value": 20}],
        "states": [{"t_ms": 30, "name": "combat_phase", "value": "repayment_window"}],
    }

    def tree() -> dict:
        return _node("Main", "Node2D", "/root/Main")

    def handle_telemetry(_request: dict) -> dict:
        return {"status": "success", "data": trace}

    port, thread = start_flexible_bridge(
        tree,
        method_handlers={"telemetry.get": handle_telemetry},
        max_requests=8,
    )
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(playtest_file), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "success", result
    assert [assertion["kind"] for assertion in result["assertions"]] == [
        "assert_event_count",
        "assert_event_sequence",
        "assert_metric_range",
        "assert_state_entered",
    ]
    assert result["assertions"][0]["count"] == 1


def test_telemetry_event_count_fails_when_event_missing(monkeypatch, tmp_path: Path) -> None:
    playtest_file = tmp_path / "telemetry_missing_event.yml"
    playtest_file.write_text(
        """
name: telemetry_missing_event
scene: res://main.tscn
steps:
  - assert_event_count:
      event: dash_started
      min: 1
""".strip(),
        encoding="utf8",
    )
    trace = {
        "schema_version": "sight.telemetry_trace.v1",
        "run_id": "trace-1",
        "events": [],
        "metrics": [],
        "states": [],
    }

    def tree() -> dict:
        return _node("Main", "Node2D", "/root/Main")

    def handle_telemetry(_request: dict) -> dict:
        return {"status": "success", "data": trace}

    port, thread = start_flexible_bridge(
        tree,
        method_handlers={"telemetry.get": handle_telemetry},
        max_requests=4,
    )
    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(playtest_file), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    result = response["data"]["playtest_result"]
    assert response["status"] == "failed", result
    assert result["failed_step"]["assertion"] == "assert_event_count"
    assert "dash_started" in result["failed_step"]["message"]
