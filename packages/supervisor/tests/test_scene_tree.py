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


def start_scene_tree_bridge() -> tuple[int, threading.Thread]:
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
            assert b"scene_tree.get" in request
            response = {
                "id": "test",
                "status": "success",
                "data": {
                    "root": {
                        "name": "Main",
                        "type": "Node2D",
                        "path": "/root/Main",
                        "children": [
                            {"name": "Player", "type": "CharacterBody2D", "path": "/root/Main/Player", "children": []}
                        ],
                    }
                },
                "errors": [],
            }
            connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        server.close()

    thread = threading.Thread(target=serve_once, daemon=True)
    thread.start()
    return port, thread


def test_scene_tree_response_validates(monkeypatch) -> None:
    port, thread = start_scene_tree_bridge()

    _, response = run_cli(
        ["scene-tree", "--project", str(MINIMAL_PROJECT), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    assert response["status"] == "success"
    assert response["data"]["scene_tree"]["root"]["name"] == "Main"
    assert response["data"]["scene_tree"]["root"]["children"][0]["name"] == "Player"


def test_scene_tree_nodes_include_path_type_and_name(monkeypatch) -> None:
    port, thread = start_scene_tree_bridge()

    _, response = run_cli(
        ["scene-tree", "--project", str(MINIMAL_PROJECT), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    node = response["data"]["scene_tree"]["root"]["children"][0]
    assert set(node) >= {"path", "type", "name"}


def test_missing_scene_tree_bridge_returns_structured_failure(monkeypatch) -> None:
    _, response = run_cli(
        ["scene-tree", "--project", str(MINIMAL_PROJECT), "--port", "9", "--timeout-ms", "10", "--json"],
        monkeypatch,
    )

    assert response["status"] == "not_available"
    assert response["errors"][0]["category"] == "process_error"
    assert response["errors"][0]["suggested_next_action"]
