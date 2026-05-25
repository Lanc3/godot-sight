import json
import socket
import threading
from pathlib import Path

from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]
BROKEN_PROJECT = ROOT / "packages" / "examples" / "broken_script_project"
PLAYTEST_PROJECT = ROOT / "packages" / "examples" / "playtest_project"
FAILING = PLAYTEST_PROJECT / "playtests" / "failing_inventory.yml"


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def start_missing_inventory_bridge() -> tuple[int, threading.Thread]:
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
                "project_name": "Playtest Fixture Project",
                "godot_version": "4.3",
                "current_scene": "res://main.tscn",
            }
            connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
            request = json.loads(connection.recv(4096).decode("utf8"))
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
            connection.sendall(json.dumps(response).encode("utf8") + b"\n")
        server.close()

    thread = threading.Thread(target=serve_once, daemon=True)
    thread.start()
    return port, thread


def test_report_created_for_failed_verify(monkeypatch) -> None:
    _, response = run_cli(["verify", "--project", str(BROKEN_PROJECT), "--json"], monkeypatch)

    report = Path(response["evidence"]["report_file"])
    text = report.read_text(encoding="utf8")
    assert report.exists()
    assert "Suggested Next Actions" in text
    assert "Expected expression" in text


def test_report_created_for_failed_playtest(monkeypatch) -> None:
    port, thread = start_missing_inventory_bridge()

    _, response = run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(FAILING), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    report = Path(response["data"]["playtest_result"]["report_path"])
    assert response["status"] == "failed"
    assert report.exists()
    assert "Inventory" in report.read_text(encoding="utf8")


def test_report_latest_command_returns_json_links(monkeypatch) -> None:
    run_cli(["verify", "--project", str(BROKEN_PROJECT), "--json"], monkeypatch)

    _, response = run_cli(["report", "latest", "--project", str(BROKEN_PROJECT), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert Path(response["data"]["report"]["markdown_path"]).exists()
    assert Path(response["data"]["report"]["result_json_path"]).exists()
    assert response["data"]["report"]["suggested_next_action"]


def test_report_latest_returns_non_null_paths_after_playtest(monkeypatch) -> None:
    """Regression test: playtest runs must include result.json + logs.txt so
    `report latest` returns non-null `result_json_path` and `logs_path` (the
    bug observed during the v0.9.0 live smoke test)."""
    port, thread = start_missing_inventory_bridge()
    run_cli(
        ["playtest", "--project", str(PLAYTEST_PROJECT), "--file", str(FAILING), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=1)

    _, response = run_cli(
        ["report", "latest", "--project", str(PLAYTEST_PROJECT), "--json"],
        monkeypatch,
    )

    assert response["status"] == "success"
    report = response["data"]["report"]
    assert Path(report["markdown_path"]).exists()
    assert report["result_json_path"] is not None, "playtest run must populate result.json"
    assert report["logs_path"] is not None, "playtest run must populate logs.txt"
    assert Path(report["result_json_path"]).exists()
    assert Path(report["logs_path"]).exists()
