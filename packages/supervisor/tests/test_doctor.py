import json
import sys

from godot_sight_supervisor.cli import main


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def test_doctor_returns_json_envelope(monkeypatch) -> None:
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv("GODOT_SIGHT_GODOT_PATH", raising=False)

    exit_code, response = run_cli(["doctor", "--json"], monkeypatch)

    assert exit_code == 0
    assert set(response) == {
        "status",
        "command",
        "duration_ms",
        "data",
        "errors",
        "warnings",
        "evidence",
    }
    assert response["command"] == "doctor"
    assert isinstance(response["duration_ms"], int)


def test_doctor_reports_missing_godot_as_not_available(monkeypatch) -> None:
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv("GODOT_SIGHT_GODOT_PATH", raising=False)

    _, response = run_cli(["doctor", "--json"], monkeypatch)

    assert response["status"] == "not_available"
    assert response["data"]["godot"]["available"] is False
    assert response["errors"][0]["category"] == "missing_dependency"
    assert "Godot executable" in response["errors"][0]["message"]


def test_doctor_reports_configured_godot_path(monkeypatch) -> None:
    monkeypatch.setenv("PATH", "")
    monkeypatch.setenv("GODOT_SIGHT_GODOT_PATH", sys.executable)

    _, response = run_cli(["doctor", "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["data"]["godot"]["available"] is True
    assert response["data"]["godot"]["path"] == sys.executable
    assert response["evidence"]["godot_path_source"] == "GODOT_SIGHT_GODOT_PATH"
