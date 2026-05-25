import json
import socket
import threading
from pathlib import Path

from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]
MINIMAL_PROJECT = ROOT / "packages" / "examples" / "minimal_project"


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def start_input_bridge(status: str = "success") -> tuple[int, threading.Thread]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    def serve_once() -> None:
        connection, _ = server.accept()
        with connection:
            handshake = {
                "type": "hello",
                "protocol_version": "1",
                "project_name": "Minimal Sight Project",
                "godot_version": "4.3",
                "current_scene": "res://main.tscn",
            }
            connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
            request = json.loads(connection.recv(4096).decode("utf8"))
            assert request["method"] == "input.action"
            assert request["params"]["action"] == "ui_accept"
            assert request["params"]["duration_ms"] == 125
            response = {
                "id": request["id"],
                "status": status,
                "data": {"action": "ui_accept", "duration_ms": 125},
                "errors": []
                if status == "success"
                else [{"category": "runtime_error", "message": "Unknown input action: ui_accept"}],
            }
            connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        server.close()

    thread = threading.Thread(target=serve_once, daemon=True)
    thread.start()
    return port, thread


def test_input_action_sends_request_and_saves_trace(monkeypatch) -> None:
    port, thread = start_input_bridge()

    _, response = run_cli(
        [
            "input",
            "--project",
            str(MINIMAL_PROJECT),
            "--action",
            "ui_accept",
            "--duration-ms",
            "125",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=1)

    assert response["status"] == "success"
    assert response["data"]["input"]["action"] == "ui_accept"
    assert Path(response["evidence"]["trace_file"]).exists()


def test_unknown_input_action_returns_failed(monkeypatch) -> None:
    port, thread = start_input_bridge(status="failed")

    _, response = run_cli(
        [
            "input",
            "--project",
            str(MINIMAL_PROJECT),
            "--action",
            "ui_accept",
            "--duration-ms",
            "125",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=1)

    assert response["status"] == "failed"
    assert response["errors"][0]["category"] == "runtime_error"
    assert "Unknown input action" in response["errors"][0]["message"]


def test_input_duration_is_honored(monkeypatch) -> None:
    port, thread = start_input_bridge()

    _, response = run_cli(
        [
            "input",
            "--project",
            str(MINIMAL_PROJECT),
            "--action",
            "ui_accept",
            "--duration-ms",
            "125",
            "--port",
            str(port),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=1)

    assert response["data"]["input"]["duration_ms"] == 125
