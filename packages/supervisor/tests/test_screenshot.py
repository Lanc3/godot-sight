import base64
import json
import socket
import threading
from pathlib import Path

from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]
MINIMAL_PROJECT = ROOT / "packages" / "examples" / "minimal_project"
PNG_1X1 = base64.b64encode(
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
    b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
).decode("ascii")


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def start_screenshot_bridge() -> tuple[int, threading.Thread]:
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
            request = connection.recv(4096)
            assert b"screenshot.capture" in request
            response = {
                "id": "test",
                "status": "success",
                "data": {
                    "image_base64": PNG_1X1,
                    "mime_type": "image/png",
                    "width": 1,
                    "height": 1,
                },
                "errors": [],
            }
            connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        server.close()

    thread = threading.Thread(target=serve_once, daemon=True)
    thread.start()
    return port, thread


def test_screenshot_command_creates_image_path(monkeypatch) -> None:
    port, thread = start_screenshot_bridge()

    _, response = run_cli(
        ["screenshot", "--project", str(MINIMAL_PROJECT), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    assert response["status"] == "success"
    assert Path(response["data"]["screenshot"]["path"]).exists()
    assert response["data"]["screenshot"]["mime_type"] == "image/png"
    assert "screenshot" in Path(response["evidence"]["report_file"]).read_text(encoding="utf8").lower()


def test_screenshot_missing_runtime_returns_not_available(monkeypatch) -> None:
    _, response = run_cli(
        ["screenshot", "--project", str(MINIMAL_PROJECT), "--port", "9", "--timeout-ms", "10", "--json"],
        monkeypatch,
    )

    assert response["status"] == "not_available"
    assert response["errors"][0]["category"] == "process_error"


def test_screenshot_metadata_contains_viewport_size(monkeypatch) -> None:
    port, thread = start_screenshot_bridge()

    _, response = run_cli(
        ["screenshot", "--project", str(MINIMAL_PROJECT), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    assert response["data"]["screenshot"]["width"] == 1
    assert response["data"]["screenshot"]["height"] == 1
