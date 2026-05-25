import base64
import json
import socket
import sys
import threading
from pathlib import Path

from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]
AGENT_PROJECT = ROOT / "packages" / "examples" / "agent_loop_project"
SMOKE = AGENT_PROJECT / "playtests" / "smoke.yml"
FAILING = AGENT_PROJECT / "playtests" / "failing_goal.yml"
PNG_1X1 = base64.b64encode(
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
    b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
).decode("ascii")


def run_cli(args: list[str], monkeypatch) -> dict:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))
    main(args)
    assert captured, "CLI should print a JSON response"
    return json.loads(captured[0])


def configure_fake_godot(tmp_path, monkeypatch) -> None:
    fake_godot = tmp_path / "fake_godot.py"
    fake_godot.write_text("import time\nprint('agent loop running', flush=True)\ntime.sleep(30)\n", encoding="utf8")
    monkeypatch.setenv("GODOT_SIGHT_GODOT_PATH", sys.executable)
    monkeypatch.setenv("GODOT_SIGHT_GODOT_ARGS", str(fake_godot))


def start_agent_bridge(include_goal: bool = True, requests: int = 5) -> tuple[int, threading.Thread]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(requests)
    port = server.getsockname()[1]

    def root() -> dict:
        children = [{"name": "Player", "type": "Node2D", "path": "/root/Main/Player", "children": []}]
        if include_goal:
            children.append({"name": "Goal", "type": "Area2D", "path": "/root/Main/Goal", "children": []})
        return {"name": "Main", "type": "Node2D", "path": "/root/Main", "children": children}

    def serve() -> None:
        for _ in range(requests):
            connection, _ = server.accept()
            with connection:
                handshake = {
                    "type": "hello",
                    "protocol_version": "1",
                    "project_name": "Agent Loop Project",
                    "godot_version": "4.3",
                    "current_scene": "res://main.tscn",
                }
                connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                request = json.loads(connection.recv(65536).decode("utf8"))
                if request["method"] == "scene_tree.get":
                    data = {"root": root()}
                elif request["method"] == "screenshot.capture":
                    data = {"image_base64": PNG_1X1, "mime_type": "image/png", "width": 1, "height": 1}
                else:
                    data = request["params"]
                response = {"id": request["id"], "status": "success", "data": data, "errors": []}
                connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        server.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, thread


def test_successful_agent_loop_passes(tmp_path, monkeypatch) -> None:
    port, thread = start_agent_bridge(include_goal=True, requests=5)

    assert run_cli(["verify", "--project", str(AGENT_PROJECT), "--json"], monkeypatch)["status"] == "success"
    configure_fake_godot(tmp_path, monkeypatch)
    assert run_cli(["run", "--project", str(AGENT_PROJECT), "--scene", "res://main.tscn", "--json"], monkeypatch)["status"] == "success"
    assert run_cli(["scene-tree", "--project", str(AGENT_PROJECT), "--port", str(port), "--json"], monkeypatch)["status"] == "success"
    assert run_cli(["screenshot", "--project", str(AGENT_PROJECT), "--port", str(port), "--json"], monkeypatch)["status"] == "success"
    assert run_cli(
        ["input", "--project", str(AGENT_PROJECT), "--action", "ui_accept", "--duration-ms", "100", "--port", str(port), "--json"],
        monkeypatch,
    )["status"] == "success"
    playtest = run_cli(["playtest", "--project", str(AGENT_PROJECT), "--file", str(SMOKE), "--port", str(port), "--json"], monkeypatch)
    stop = run_cli(["stop", "--project", str(AGENT_PROJECT), "--json"], monkeypatch)
    thread.join(timeout=1)

    assert playtest["status"] == "success"
    assert stop["status"] == "success"


def test_failed_agent_playtest_produces_useful_report(monkeypatch) -> None:
    port, thread = start_agent_bridge(include_goal=False, requests=1)

    response = run_cli(["playtest", "--project", str(AGENT_PROJECT), "--file", str(FAILING), "--port", str(port), "--json"], monkeypatch)
    thread.join(timeout=1)

    report = Path(response["data"]["playtest_result"]["report_path"])
    assert response["status"] == "failed"
    assert response["data"]["playtest_result"]["failed_step"]["assertion"] == "assert_node_exists"
    assert "Goal" in report.read_text(encoding="utf8")
