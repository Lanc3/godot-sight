import json
import socket
import threading
import time
from pathlib import Path

import yaml

from godot_sight_supervisor.cli import main
from godot_sight_supervisor import playwrite as playwrite_module
from godot_sight_supervisor.playwrite import parse_playwrite

ROOT = Path(__file__).resolve().parents[3]
PLAYTEST_PROJECT = ROOT / "packages" / "examples" / "playtest_project"
MINIMAL_REPLAY = PLAYTEST_PROJECT / "playwrites" / "minimal_replay.playwrite.yml"
KEYBOARD_MOUSE_REPLAY = PLAYTEST_PROJECT / "playwrites" / "keyboard_mouse_replay.playwrite.yml"
WRAPPER_PLAYWRITE_SMOKE = PLAYTEST_PROJECT / "playtests" / "wrapper_playwrite_smoke.yml"
MISSING_SCHEMA = PLAYTEST_PROJECT / "playwrites" / "missing_schema.playwrite.yml"
UNSUPPORTED_EVENT = PLAYTEST_PROJECT / "playwrites" / "unsupported_event.playwrite.yml"

# 1x1 transparent PNG used by wrapper playtest screenshot evidence checks.
TINY_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAA"
    "DUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)


def write_successful_replay_result(path: Path, *, playwrite_name: str = "minimal_replay") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "playwrite_result": {
                    "status": "success",
                    "playwrite": playwrite_name,
                    "scene": "res://main.tscn",
                    "events_replayed": 3,
                },
                "errors": [],
            }
        ),
        encoding="utf8",
    )


def has_nested_key(value, forbidden_keys: set[str]) -> bool:
    if isinstance(value, dict):
        return any(key in forbidden_keys or has_nested_key(child, forbidden_keys) for key, child in value.items())
    if isinstance(value, list):
        return any(has_nested_key(child, forbidden_keys) for child in value)
    return False


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


SAMPLE_CAPTURE_PAYLOAD = {
    "scene": "res://main.tscn",
    "replay_environment": {"viewport": {"width": 1280, "height": 720}},
    "warnings": ["Focus gap: game window was unfocused during capture."],
    "focus_gaps": [{"start_ms": 120, "duration_ms": 400}],
    "events": [
        {"wait_ms": 50},
        {
            "key": {
                "physical_keycode": 65,
                "keycode": 65,
                "key_label": "A",
                "pressed": True,
            }
        },
        {
            "mouse_click": {
                "x": 100.0,
                "y": 200.0,
                "button": "left",
                "pressed": True,
            }
        },
    ],
}


def start_capture_bridge(
    *,
    capture_payload: dict | None = None,
    stop_status: str = "success",
) -> tuple[int, threading.Thread, list[str]]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(10)
    port = server.getsockname()[1]
    payload = capture_payload if capture_payload is not None else SAMPLE_CAPTURE_PAYLOAD
    methods_called: list[str] = []
    capturing = False

    def serve() -> None:
        nonlocal capturing
        try:
            for _ in range(4):
                connection, _ = server.accept()
                with connection:
                    handshake = {
                        "type": "hello",
                        "protocol_version": "1",
                        "project_name": "Playwrite Capture Fixture",
                        "godot_version": "4.6",
                        "current_scene": "res://main.tscn",
                    }
                    connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                    raw = connection.recv(65536)
                    if not raw:
                        continue
                    request = json.loads(raw.decode("utf8"))
                    method = request.get("method", "")
                    methods_called.append(method)
                    if method == "playwrite.capture.start":
                        capturing = True
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {"capturing": True},
                            "errors": [],
                        }
                    elif method == "playwrite.capture.stop":
                        if stop_status != "success":
                            response = {
                                "id": request["id"],
                                "status": "failed",
                                "data": {},
                                "errors": [
                                    {
                                        "category": "runtime_error",
                                        "message": "Mock capture stop failure.",
                                    }
                                ],
                            }
                        else:
                            response = {
                                "id": request["id"],
                                "status": "success",
                                "data": payload,
                                "errors": [],
                            }
                        capturing = False
                    else:
                        response = {
                            "id": request["id"],
                            "status": "unsupported",
                            "data": {},
                            "errors": [{"category": "runtime_error", "message": "Unsupported bridge method."}],
                        }
                    connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        finally:
            server.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, thread, methods_called


def start_playwrite_bridge(
    *,
    replay_status: str = "success",
    replay_errors: list | None = None,
    runtime_viewport: dict | None = None,
    contamination: dict | None = None,
    max_requests: int = 2,
) -> tuple[int, threading.Thread, list[dict]]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(10)
    port = server.getsockname()[1]
    received_replay_payloads: list[dict] = []
    runtime = runtime_viewport or {"width": 1280, "height": 720}
    contamination_payload = contamination or {"detected": False, "event_count": 0}

    def serve() -> None:
        try:
            for _ in range(max_requests):
                connection, _ = server.accept()
                with connection:
                    handshake = {
                        "type": "hello",
                        "protocol_version": "1",
                        "project_name": "Playwrite Fixture Project",
                        "godot_version": "4.6",
                        "current_scene": "res://main.tscn",
                    }
                    connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                    raw = connection.recv(65536)
                    if not raw:
                        continue
                    request = json.loads(raw.decode("utf8"))
                    method = request.get("method", "")
                    if method == "playwrite.runtime.get":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {
                                "scene": "res://main.tscn",
                                "replay_environment": {"viewport": runtime},
                            },
                            "errors": [],
                        }
                    elif method == "playwrite.replay":
                        received_replay_payloads.append(request.get("params", {}))
                        response = {
                            "id": request["id"],
                            "status": replay_status,
                            "data": {
                                "events_replayed": len(request.get("params", {}).get("events", [])),
                                "contamination": contamination_payload,
                            },
                            "errors": replay_errors or [],
                        }
                    else:
                        response = {
                            "id": request["id"],
                            "status": "unsupported",
                            "data": {},
                            "errors": [{"category": "runtime_error", "message": "Unsupported bridge method."}],
                        }
                    connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        finally:
            server.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, thread, received_replay_payloads


def start_wrapper_playtest_bridge() -> tuple[int, threading.Thread, list[str]]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(10)
    port = server.getsockname()[1]
    methods_called: list[str] = []

    def serve() -> None:
        try:
            for _ in range(4):
                connection, _ = server.accept()
                with connection:
                    handshake = {
                        "type": "hello",
                        "protocol_version": "1",
                        "project_name": "Wrapper Playtest Fixture",
                        "godot_version": "4.6",
                        "current_scene": "res://main.tscn",
                    }
                    connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                    raw = connection.recv(65536)
                    if not raw:
                        continue
                    request = json.loads(raw.decode("utf8"))
                    method = request.get("method", "")
                    methods_called.append(method)
                    if method == "playwrite.runtime.get":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {
                                "scene": "res://main.tscn",
                                "replay_environment": {"viewport": {"width": 1280, "height": 720}},
                            },
                            "errors": [],
                        }
                    elif method == "playwrite.replay":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {"events_replayed": len(request.get("params", {}).get("events", []))},
                            "errors": [],
                        }
                    elif method == "scene_tree.get":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {"root": {"name": "Main", "type": "Node2D", "path": "/root/Main", "children": []}},
                            "errors": [],
                        }
                    elif method == "screenshot.capture":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {
                                "image_base64": TINY_PNG_BASE64,
                                "mime_type": "image/png",
                                "width": 1,
                                "height": 1,
                            },
                            "errors": [],
                        }
                    else:
                        response = {
                            "id": request["id"],
                            "status": "unsupported",
                            "data": {},
                            "errors": [{"category": "runtime_error", "message": "Unsupported bridge method."}],
                        }
                    connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        finally:
            server.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, thread, methods_called


def test_parse_playwrite_reads_schema_and_events() -> None:
    playwrite = parse_playwrite(MINIMAL_REPLAY)

    assert playwrite["schema_version"] == "1"
    assert playwrite["name"] == "minimal_replay"
    assert playwrite["scene"] == "res://main.tscn"
    assert len(playwrite["events"]) >= 2


def test_keyboard_mouse_playwrite_fixture_is_safe_and_parseable() -> None:
    playwrite = parse_playwrite(KEYBOARD_MOUSE_REPLAY)
    event_kinds = [next(iter(event.keys())) for event in playwrite["events"]]

    assert playwrite["name"] == "keyboard_mouse_replay"
    assert playwrite["scene"] == "res://main.tscn"
    assert "key" in event_kinds
    assert "mouse_click" in event_kinds
    assert not has_nested_key(playwrite, {"text", "key_label", "resolved_text"})


def test_minimal_playwrite_replay_succeeds(monkeypatch) -> None:
    port, thread, payloads = start_playwrite_bridge()

    _, response = run_cli(
        [
            "playwrite",
            "replay",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(MINIMAL_REPLAY),
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    assert response["command"] == "playwrite-replay"
    result = response["data"]["playwrite_result"]
    assert result["status"] == "success"
    assert result["playwrite"] == "minimal_replay"
    assert result["events_replayed"] >= 1
    assert Path(result["report_path"]).exists()

    run_dir = Path(result["report_path"]).parent
    result_json = run_dir / "result.json"
    logs_txt = run_dir / "logs.txt"
    assert result_json.exists()
    assert logs_txt.exists()
    assert "Godot Sight playwrite log" in logs_txt.read_text(encoding="utf8")

    assert response["evidence"]["result_file"] == str(result_json)
    assert response["evidence"]["logs_file"] == str(logs_txt)

    assert payloads, "bridge should receive playwrite.replay payload"
    assert len(payloads[0].get("events", [])) >= 2


def test_playwrite_replay_timeout_covers_long_wait_events(monkeypatch, tmp_path) -> None:
    playwrite_path = tmp_path / "long_wait.playwrite.yml"
    playwrite_path.write_text(
        """
schema_version: '1'
name: long_wait
scene: res://main.tscn
events:
  - wait_ms: 45000
  - key:
      key_label: Alt
      keycode: 4194328
      physical_keycode: 4194328
      pressed: true
""",
        encoding="utf8",
    )
    calls: list[dict] = []

    def fake_call_bridge_method(host, port, method, params, timeout_ms):
        calls.append({"method": method, "timeout_ms": timeout_ms})
        if method == "playwrite.runtime.get":
            return (
                {
                    "status": "success",
                    "data": {
                        "scene": "res://main.tscn",
                        "replay_environment": {"viewport": {"width": 1280, "height": 720}},
                    },
                    "errors": [],
                },
                None,
            )
        return (
            {
                "status": "success",
                "data": {"events_replayed": len(params.get("events", []))},
                "errors": [],
            },
            None,
        )

    monkeypatch.setattr(playwrite_module, "call_bridge_method", fake_call_bridge_method)

    response = playwrite_module.run_playwrite_replay(
        project_path=str(tmp_path),
        playwrite_file=str(playwrite_path),
        timeout_ms=10000,
    )

    assert response["status"] == "success"
    replay_call = next(call for call in calls if call["method"] == "playwrite.replay")
    assert replay_call["timeout_ms"] >= 55000


def test_playwrite_replay_stops_managed_runtime_after_replay(monkeypatch) -> None:
    port, thread, _ = start_playwrite_bridge()
    stop_calls: list[str] = []

    monkeypatch.setattr(
        playwrite_module,
        "read_runtime_state",
        lambda project_path: {
            "status": "success",
            "data": {"process": {"running": True, "pid": 1234, "run_id": "managed-run"}},
        },
    )
    monkeypatch.setattr(
        playwrite_module,
        "stop_project",
        lambda project_path: stop_calls.append(project_path)
        or {
            "status": "success",
            "data": {"process": {"running": False, "pid": 1234, "run_id": "managed-run"}},
        },
    )

    response = playwrite_module.run_playwrite_replay(
        project_path=str(PLAYTEST_PROJECT),
        playwrite_file=str(MINIMAL_REPLAY),
        port=port,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    result = response["data"]["playwrite_result"]
    assert result["managed_runtime_stopped"] is True
    assert stop_calls == [str(PLAYTEST_PROJECT.resolve())]


def test_playwrite_replay_leaves_unmanaged_runtime_running(monkeypatch) -> None:
    port, thread, _ = start_playwrite_bridge()
    stop_calls: list[str] = []

    monkeypatch.setattr(
        playwrite_module,
        "read_runtime_state",
        lambda project_path: {
            "status": "not_available",
            "data": {"process": {"running": False, "pid": None, "run_id": None}},
        },
    )
    monkeypatch.setattr(
        playwrite_module,
        "stop_project",
        lambda project_path: stop_calls.append(project_path),
    )

    response = playwrite_module.run_playwrite_replay(
        project_path=str(PLAYTEST_PROJECT),
        playwrite_file=str(MINIMAL_REPLAY),
        port=port,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    result = response["data"]["playwrite_result"]
    assert "managed_runtime_stopped" not in result
    assert stop_calls == []


def test_missing_schema_version_fails(monkeypatch) -> None:
    MISSING_SCHEMA.write_text(
        "name: bad\nscene: res://main.tscn\nevents:\n  - wait_ms: 10\n",
        encoding="utf8",
    )
    try:
        _, response = run_cli(
            [
                "playwrite",
                "replay",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(MISSING_SCHEMA),
                "--json",
            ],
            monkeypatch,
        )
        assert response["status"] == "failed"
        assert any("schema_version" in err.get("message", "").lower() for err in response["errors"])
    finally:
        MISSING_SCHEMA.unlink(missing_ok=True)


def test_unsupported_schema_version_fails(monkeypatch) -> None:
    bad_file = PLAYTEST_PROJECT / "playwrites" / "bad_schema.playwrite.yml"
    bad_file.write_text(
        'schema_version: "99"\nname: bad\nscene: res://main.tscn\nevents:\n  - wait_ms: 10\n',
        encoding="utf8",
    )
    try:
        _, response = run_cli(
            [
                "playwrite",
                "replay",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(bad_file),
                "--json",
            ],
            monkeypatch,
        )
        assert response["status"] == "failed"
        assert any("schema" in err.get("message", "").lower() for err in response["errors"])
    finally:
        bad_file.unlink(missing_ok=True)


def test_unsupported_replay_event_fails(monkeypatch) -> None:
    UNSUPPORTED_EVENT.write_text(
        'schema_version: "1"\nname: bad_event\nscene: res://main.tscn\nevents:\n  - joypad_button:\n      device: 0\n',
        encoding="utf8",
    )
    try:
        _, response = run_cli(
            [
                "playwrite",
                "replay",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(UNSUPPORTED_EVENT),
                "--json",
            ],
            monkeypatch,
        )
        assert response["status"] == "failed"
        assert any("unsupported" in err.get("message", "").lower() for err in response["errors"])
    finally:
        UNSUPPORTED_EVENT.unlink(missing_ok=True)


def test_bridge_replay_failure_reports_evidence(monkeypatch) -> None:
    port, thread, _ = start_playwrite_bridge(
        replay_status="failed",
        replay_errors=[{"category": "runtime_error", "message": "Mock replay failure."}],
    )

    _, response = run_cli(
        [
            "playwrite",
            "replay",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(MINIMAL_REPLAY),
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "failed"
    result = response["data"]["playwrite_result"]
    assert result["status"] == "failed"
    assert Path(result["report_path"]).exists()
    report_text = Path(result["report_path"]).read_text(encoding="utf8")
    assert "failed" in report_text.lower()
    assert response["evidence"]["report_file"] == result["report_path"]


def test_capture_stop_writes_draft_playwrite(monkeypatch) -> None:
    port, thread, methods = start_capture_bridge()
    draft_dir = PLAYTEST_PROJECT / ".godot_sight" / "playwrites"
    draft_path = draft_dir / "menu_flow.playwrite.yml"
    draft_path.unlink(missing_ok=True)

    _, start_response = run_cli(
        [
            "playwrite",
            "capture",
            "start",
            "--project",
            str(PLAYTEST_PROJECT),
            "--name",
            "menu_flow",
            "--scene",
            "res://main.tscn",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    _, stop_response = run_cli(
        [
            "playwrite",
            "capture",
            "stop",
            "--project",
            str(PLAYTEST_PROJECT),
            "--name",
            "menu_flow",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert start_response["status"] == "success"
    assert stop_response["status"] == "success"
    assert stop_response["command"] == "playwrite-capture-stop"
    assert draft_path.exists()

    saved = parse_playwrite(draft_path)
    assert saved["name"] == "menu_flow"
    assert saved["scene"] == "res://main.tscn"
    assert saved["schema_version"] == "1"
    assert len(saved["events"]) >= 2
    key_events = [event for event in saved["events"] if "key" in event]
    assert key_events
    assert "physical_keycode" in key_events[0]["key"]
    assert "text" not in key_events[0]["key"]

    result = stop_response["data"]["playwrite_capture_result"]
    assert result["draft_path"] == str(draft_path)
    assert result["events_captured"] >= 2
    assert "playwrite.capture.start" in methods
    assert "playwrite.capture.stop" in methods

    draft_path.unlink(missing_ok=True)


def test_capture_stop_includes_focus_gap_warnings(monkeypatch) -> None:
    port, thread, _ = start_capture_bridge()
    draft_path = PLAYTEST_PROJECT / ".godot_sight" / "playwrites" / "focus_gap_flow.playwrite.yml"
    draft_path.unlink(missing_ok=True)

    run_cli(
        [
            "playwrite",
            "capture",
            "start",
            "--project",
            str(PLAYTEST_PROJECT),
            "--name",
            "focus_gap_flow",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    _, stop_response = run_cli(
        [
            "playwrite",
            "capture",
            "stop",
            "--project",
            str(PLAYTEST_PROJECT),
            "--name",
            "focus_gap_flow",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    warnings = stop_response["data"]["playwrite_capture_result"].get("warnings") or []
    assert any("focus" in warning.lower() for warning in warnings)
    saved = parse_playwrite(draft_path)
    assert saved.get("warnings")
    draft_path.unlink(missing_ok=True)


def test_capture_stop_fails_when_bridge_errors(monkeypatch) -> None:
    port, thread, _ = start_capture_bridge(stop_status="failed")

    run_cli(
        [
            "playwrite",
            "capture",
            "start",
            "--project",
            str(PLAYTEST_PROJECT),
            "--name",
            "failed_capture",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    _, stop_response = run_cli(
        [
            "playwrite",
            "capture",
            "stop",
            "--project",
            str(PLAYTEST_PROJECT),
            "--name",
            "failed_capture",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert stop_response["status"] == "failed"
    draft_path = PLAYTEST_PROJECT / ".godot_sight" / "playwrites" / "failed_capture.playwrite.yml"
    assert not draft_path.exists()


def test_capture_stop_recovers_draft_written_when_game_exits(tmp_path) -> None:
    draft_dir = tmp_path / ".godot_sight" / "playwrites"
    draft_dir.mkdir(parents=True)
    draft_path = draft_dir / "closed_game.playwrite.yml"
    draft_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": "1",
                "name": "closed_game",
                "scene": "res://main.tscn",
                "events": [{"wait_ms": 25}, {"mouse_click": {"x": 10, "y": 20, "button": "left", "pressed": True}}],
                "warnings": ["Capture ended because the game exited."],
            },
            sort_keys=False,
        ),
        encoding="utf8",
    )
    unused = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    unused.bind(("127.0.0.1", 0))
    port = unused.getsockname()[1]
    unused.close()

    response = playwrite_module.run_playwrite_capture_stop(
        project_path=str(tmp_path),
        name="closed_game",
        port=port,
        timeout_ms=200,
    )

    assert response["status"] == "success"
    result = response["data"]["playwrite_capture_result"]
    assert result["status"] == "success"
    assert result["draft_path"] == str(draft_path)
    assert result["events_captured"] == 2
    assert result["recovered_from_shutdown"] is True
    assert any("game exited" in warning.lower() for warning in response["warnings"])


def test_capture_stop_waits_briefly_for_shutdown_draft(tmp_path) -> None:
    draft_dir = tmp_path / ".godot_sight" / "playwrites"
    draft_path = draft_dir / "delayed_close.playwrite.yml"
    unused = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    unused.bind(("127.0.0.1", 0))
    port = unused.getsockname()[1]
    unused.close()

    def write_later() -> None:
        time.sleep(0.25)
        draft_dir.mkdir(parents=True)
        draft_path.write_text(
            yaml.safe_dump(
                {
                    "schema_version": "1",
                    "name": "delayed_close",
                    "scene": "res://main.tscn",
                    "events": [{"wait_ms": 1}],
                    "warnings": ["Capture ended because the game exited."],
                },
                sort_keys=False,
            ),
            encoding="utf8",
        )

    thread = threading.Thread(target=write_later)
    thread.start()
    response = playwrite_module.run_playwrite_capture_stop(
        project_path=str(tmp_path),
        name="delayed_close",
        port=port,
        timeout_ms=2000,
    )
    thread.join(timeout=1)

    assert response["status"] == "success"
    assert response["data"]["playwrite_capture_result"]["recovered_from_shutdown"] is True
    assert response["data"]["playwrite_capture_result"]["events_captured"] == 1


VIEWPORT_MISMATCH_PLAYWRITE = PLAYTEST_PROJECT / "playwrites" / "viewport_mismatch.playwrite.yml"


def test_viewport_mismatch_warns_and_scales_coordinates(monkeypatch) -> None:
    VIEWPORT_MISMATCH_PLAYWRITE.write_text(
        """\
schema_version: "1"
name: viewport_mismatch
scene: res://main.tscn
replay_environment:
  viewport:
    width: 1280
    height: 720
events:
  - wait_ms: 50
  - mouse_click:
      x: 640
      y: 360
      button: left
      pressed: true
""",
        encoding="utf8",
    )
    port, thread, payloads = start_playwrite_bridge(
        runtime_viewport={"width": 1920, "height": 1080},
        max_requests=3,
    )

    _, response = run_cli(
        [
            "playwrite",
            "replay",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(VIEWPORT_MISMATCH_PLAYWRITE),
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    result = response["data"]["playwrite_result"]
    compatibility = result["replay_compatibility"]
    assert compatibility["viewport_match"] is False
    assert compatibility["coordinate_scaling_applied"] is True
    assert any("viewport" in warning.lower() for warning in response["warnings"])

    replay_params = payloads[-1]
    scaled_click = replay_params["events"][1]["mouse_click"]
    assert scaled_click["x"] == 960.0
    assert scaled_click["y"] == 540.0

    VIEWPORT_MISMATCH_PLAYWRITE.unlink(missing_ok=True)


def test_strict_compatibility_fails_on_viewport_mismatch(monkeypatch) -> None:
    VIEWPORT_MISMATCH_PLAYWRITE.write_text(
        """\
schema_version: "1"
name: viewport_mismatch
scene: res://main.tscn
replay_environment:
  viewport:
    width: 1280
    height: 720
events:
  - mouse_click:
      x: 100
      y: 100
      button: left
      pressed: true
""",
        encoding="utf8",
    )
    port, thread, payloads = start_playwrite_bridge(
        runtime_viewport={"width": 640, "height": 480},
        max_requests=2,
    )

    _, response = run_cli(
        [
            "playwrite",
            "replay",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(VIEWPORT_MISMATCH_PLAYWRITE),
            "--port",
            str(port),
            "--strict-compatibility",
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "failed"
    assert not payloads, "strict mode should fail before playwrite.replay"
    assert any("compatibility" in err.get("message", "").lower() for err in response["errors"])

    VIEWPORT_MISMATCH_PLAYWRITE.unlink(missing_ok=True)


def test_speed_multiplier_reflected_in_replay_payload(monkeypatch) -> None:
    port, thread, payloads = start_playwrite_bridge(max_requests=3)

    _, response = run_cli(
        [
            "playwrite",
            "replay",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(MINIMAL_REPLAY),
            "--port",
            str(port),
            "--speed-multiplier",
            "2.0",
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    assert payloads[-1]["speed_multiplier"] == 2.0
    result = response["data"]["playwrite_result"]
    assert result["speed_multiplier"] == 2.0


def test_replay_contamination_reported(monkeypatch) -> None:
    port, thread, _ = start_playwrite_bridge(
        contamination={"detected": True, "event_count": 2},
        max_requests=3,
    )

    _, response = run_cli(
        [
            "playwrite",
            "replay",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(MINIMAL_REPLAY),
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    contamination = response["data"]["playwrite_result"]["replay_contamination"]
    assert contamination["detected"] is True
    assert contamination["event_count"] == 2
    assert any("contamination" in warning.lower() for warning in response["warnings"])


def test_promote_verified_playwrite_with_node_exists_checkpoint(monkeypatch, tmp_path) -> None:
    verified_run = tmp_path / "result.json"
    write_successful_replay_result(verified_run)
    wrapper_path = PLAYTEST_PROJECT / "playtests" / "minimal_replay_wrapper.generated.yml"

    try:
        _, response = run_cli(
            [
                "playwrite",
                "promote",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(MINIMAL_REPLAY),
                "--verified-run",
                str(verified_run),
                "--output",
                str(wrapper_path),
                "--assert-node-exists",
                "/root/Main",
                "--json",
            ],
            monkeypatch,
        )

        assert response["status"] == "success"
        assert response["command"] == "playwrite-promote"
        result = response["data"]["playwrite_promotion_result"]
        assert result["wrapper_path"] == str(wrapper_path)
        assert result["checkpoints"] == 1

        raw_wrapper = wrapper_path.read_text(encoding="utf8")
        assert "events:" not in raw_wrapper
        wrapper = yaml.safe_load(raw_wrapper)
        assert wrapper["name"] == "minimal_replay_wrapper"
        assert wrapper["scene"] == "res://main.tscn"
        assert wrapper["promotion"]["source_playwrite"] == "../playwrites/minimal_replay.playwrite.yml"
        assert wrapper["steps"] == [
            {"playwrite_replay": {"file": "../playwrites/minimal_replay.playwrite.yml"}},
            {"assert_node_exists": {"path": "/root/Main"}},
        ]
    finally:
        wrapper_path.unlink(missing_ok=True)


def test_promote_requires_evidence_checkpoint(monkeypatch, tmp_path) -> None:
    verified_run = tmp_path / "result.json"
    write_successful_replay_result(verified_run)
    wrapper_path = tmp_path / "missing_checkpoint_wrapper.yml"

    _, response = run_cli(
        [
            "playwrite",
            "promote",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(MINIMAL_REPLAY),
            "--verified-run",
            str(verified_run),
            "--output",
            str(wrapper_path),
            "--json",
        ],
        monkeypatch,
    )

    assert response["status"] == "failed"
    assert not wrapper_path.exists()
    assert any(err.get("category") == "promotion_error" for err in response["errors"])
    assert "Evidence Checkpoint" in response["errors"][0]["message"]


def test_promote_generates_supported_checkpoint_flags(monkeypatch, tmp_path) -> None:
    verified_run = tmp_path / "result.json"
    write_successful_replay_result(verified_run)
    wrapper_path = PLAYTEST_PROJECT / "playtests" / "checkpoint_flags_wrapper.generated.yml"

    try:
        _, response = run_cli(
            [
                "playwrite",
                "promote",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(MINIMAL_REPLAY),
                "--verified-run",
                str(verified_run),
                "--output",
                str(wrapper_path),
                "--assert-node-visible",
                "/root/Main/HUD",
                "--assert-text-contains",
                "/root/Main/HUD/Label",
                "Start",
                "--assert-position-changed",
                "/root/Main/Player",
                "--screenshot",
                "after_replay",
                "--json",
            ],
            monkeypatch,
        )

        assert response["status"] == "success"
        result = response["data"]["playwrite_promotion_result"]
        assert result["checkpoints"] == 4
        wrapper = yaml.safe_load(wrapper_path.read_text(encoding="utf8"))
        assert wrapper["steps"][1:] == [
            {"assert_node_visible": {"path": "/root/Main/HUD"}},
            {"assert_text_contains": {"path": "/root/Main/HUD/Label", "text": "Start"}},
            {"assert_position_changed": {"path": "/root/Main/Player", "within_ms": 1000, "min_delta": 1.0}},
            {"screenshot": {"name": "after_replay"}},
        ]
    finally:
        wrapper_path.unlink(missing_ok=True)


def test_promote_uses_portable_relative_playwrite_paths(monkeypatch) -> None:
    verified_run = PLAYTEST_PROJECT / ".godot_sight" / "runs" / "promotion-portable" / "result.json"
    wrapper_path = PLAYTEST_PROJECT / ".godot_sight" / "generated" / "wrappers" / "portable_wrapper.yml"
    write_successful_replay_result(verified_run)

    try:
        _, response = run_cli(
            [
                "playwrite",
                "promote",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(MINIMAL_REPLAY),
                "--verified-run",
                str(verified_run),
                "--output",
                str(wrapper_path),
                "--assert-node-exists",
                "/root/Main",
                "--json",
            ],
            monkeypatch,
        )

        assert response["status"] == "success"
        wrapper = yaml.safe_load(wrapper_path.read_text(encoding="utf8"))
        reference = wrapper["promotion"]["source_playwrite"]
        assert reference == "../../../playwrites/minimal_replay.playwrite.yml"
        assert wrapper["steps"][0]["playwrite_replay"]["file"] == reference
        assert "\\" not in reference
        assert ":" not in reference
    finally:
        wrapper_path.unlink(missing_ok=True)
        verified_run.unlink(missing_ok=True)


def test_promoted_wrapper_playtest_runs_playwrite_replay_step(monkeypatch, tmp_path) -> None:
    verified_run = tmp_path / "result.json"
    write_successful_replay_result(verified_run)
    wrapper_path = PLAYTEST_PROJECT / "playtests" / "runnable_wrapper.generated.yml"

    try:
        _, promotion = run_cli(
            [
                "playwrite",
                "promote",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(MINIMAL_REPLAY),
                "--verified-run",
                str(verified_run),
                "--output",
                str(wrapper_path),
                "--assert-node-exists",
                "/root/Main",
                "--json",
            ],
            monkeypatch,
        )
        assert promotion["status"] == "success"

        port, thread, methods_called = start_wrapper_playtest_bridge()
        _, response = run_cli(
            [
                "playtest",
                "--project",
                str(PLAYTEST_PROJECT),
                "--file",
                str(wrapper_path),
                "--port",
                str(port),
                "--json",
            ],
            monkeypatch,
        )
        thread.join(timeout=2)

        assert response["status"] == "success"
        result = response["data"]["playtest_result"]
        assert result["status"] == "success"
        assert result["steps_run"] == 2
        assert methods_called[:3] == ["playwrite.runtime.get", "playwrite.replay", "scene_tree.get"]
    finally:
        wrapper_path.unlink(missing_ok=True)


def test_committed_wrapper_playwrite_smoke_runs_replay_and_checkpoint(monkeypatch) -> None:
    port, thread, methods_called = start_wrapper_playtest_bridge()

    _, response = run_cli(
        [
            "playtest",
            "--project",
            str(PLAYTEST_PROJECT),
            "--file",
            str(WRAPPER_PLAYWRITE_SMOKE),
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    result = response["data"]["playtest_result"]
    assert result["status"] == "success"
    assert result["steps_run"] == 3
    assert len(result["screenshots"]) == 1
    assert methods_called == [
        "playwrite.runtime.get",
        "playwrite.replay",
        "scene_tree.get",
        "screenshot.capture",
    ]
