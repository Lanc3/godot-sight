import json
import socket
import threading
from pathlib import Path

from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]
PLAYTEST_PROJECT = ROOT / "packages" / "examples" / "playtest_project"


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def start_telemetry_bridge(max_requests: int = 4) -> tuple[int, threading.Thread]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(10)
    port = server.getsockname()[1]

    trace = {
        "schema_version": "sight.telemetry_trace.v1",
        "run_id": "trace-1",
        "events": [
            {"t_ms": 10, "name": "experiment_started", "payload": {}},
            {"t_ms": 20, "name": "dash_started", "payload": {"actor": "player"}},
        ],
        "metrics": [{"t_ms": 30, "name": "dash_debt", "value": 20}],
        "states": [{"t_ms": 40, "name": "combat_phase", "value": "repayment_window"}],
    }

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
                        "project_name": "Telemetry Fixture",
                        "godot_version": "4.6",
                        "current_scene": "res://main.tscn",
                    }
                    connection.sendall(json.dumps(handshake).encode("utf8") + b"\n")
                    raw = connection.recv(8192)
                    if not raw:
                        continue
                    request = json.loads(raw.decode("utf8"))
                    method = request.get("method")
                    params = request.get("params", {})
                    if method in {"telemetry.get", "telemetry.export"}:
                        response_trace = {**trace, **{key: value for key, value in params.items() if value}}
                        response = {"id": request["id"], "status": "success", "data": response_trace, "errors": []}
                    elif method == "telemetry.clear":
                        response = {
                            "id": request["id"],
                            "status": "success",
                            "data": {"cleared": {"events": 2, "metrics": 1, "states": 1, "run_id": "trace-2"}},
                            "errors": [],
                        }
                    else:
                        response = {
                            "id": request["id"],
                            "status": "unsupported",
                            "data": {},
                            "errors": [{"category": "runtime_error", "message": f"Unsupported {method}"}],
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


def test_telemetry_get_writes_trace_artifact(monkeypatch) -> None:
    port, thread = start_telemetry_bridge()

    _, response = run_cli(
        [
            "telemetry",
            "get",
            "--project",
            str(PLAYTEST_PROJECT),
            "--port",
            str(port),
            "--session-id",
            "session_test",
            "--experiment-id",
            "exp_test",
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    trace = response["data"]["telemetry_trace"]
    assert trace["schema_version"] == "sight.telemetry_trace.v1"
    assert trace["session_id"] == "session_test"
    assert trace["experiment_id"] == "exp_test"
    trace_file = Path(response["evidence"]["trace_file"])
    result_file = Path(response["evidence"]["result_file"])
    assert trace_file.exists()
    assert result_file.exists()
    assert json.loads(trace_file.read_text(encoding="utf8"))["events"][1]["name"] == "dash_started"


def test_telemetry_clear_reports_cleared_counts(monkeypatch) -> None:
    port, thread = start_telemetry_bridge()

    _, response = run_cli(
        ["telemetry", "clear", "--project", str(PLAYTEST_PROJECT), "--port", str(port), "--json"],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    assert response["data"]["cleared"]["events"] == 2
    assert response["data"]["cleared"]["metrics"] == 1


def test_telemetry_export_writes_requested_output(monkeypatch, tmp_path: Path) -> None:
    port, thread = start_telemetry_bridge()
    output = tmp_path / "trace.json"

    _, response = run_cli(
        [
            "telemetry",
            "export",
            "--project",
            str(PLAYTEST_PROJECT),
            "--port",
            str(port),
            "--output",
            str(output),
            "--json",
        ],
        monkeypatch,
    )
    thread.join(timeout=2)

    assert response["status"] == "success"
    assert response["data"]["export"]["path"] == str(output)
    assert json.loads(output.read_text(encoding="utf8"))["metrics"][0]["name"] == "dash_debt"
