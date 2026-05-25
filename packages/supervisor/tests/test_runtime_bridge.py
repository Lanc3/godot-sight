import json
import socket
import threading
from pathlib import Path

from godot_sight_supervisor.bridge import validate_handshake
from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]
ADDON_DIR = ROOT / "packages" / "godot-addon" / "addons" / "godot_sight_bridge"


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def start_mock_bridge(handshake: dict) -> tuple[int, threading.Thread]:
    ready = threading.Event()
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    def serve_once() -> None:
        ready.set()
        connection, _ = server.accept()
        with connection:
            connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
        server.close()

    thread = threading.Thread(target=serve_once, daemon=True)
    thread.start()
    ready.wait(timeout=1)
    return port, thread


def test_bridge_files_exist() -> None:
    assert (ADDON_DIR / "plugin.cfg").exists()
    assert (ADDON_DIR / "godot_sight_bridge.gd").exists()


def test_handshake_schema_validates() -> None:
    handshake = {
        "type": "hello",
        "protocol_version": "1",
        "project_name": "Minimal Sight Project",
        "godot_version": "4.3",
        "current_scene": "res://main.tscn",
    }

    assert validate_handshake(handshake) == []


def test_supervisor_can_connect_to_mock_bridge(monkeypatch) -> None:
    port, thread = start_mock_bridge(
        {
            "type": "hello",
            "protocol_version": "1",
            "project_name": "Minimal Sight Project",
            "godot_version": "4.3",
            "current_scene": "res://main.tscn",
        }
    )

    _, response = run_cli(["bridge-ping", "--port", str(port), "--json"], monkeypatch)
    thread.join(timeout=1)

    assert response["status"] == "success"
    assert response["data"]["bridge"]["connected"] is True
    assert response["data"]["bridge"]["protocol_version"] == "1"
    assert response["data"]["bridge"]["host"] == "127.0.0.1"
