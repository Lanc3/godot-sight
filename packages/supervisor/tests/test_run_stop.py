import json
import sys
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


def configure_fake_godot(tmp_path, monkeypatch) -> None:
    fake_godot = tmp_path / "fake_godot.py"
    fake_godot.write_text(
        "import time\nprint('fake godot started', flush=True)\ntime.sleep(30)\n",
        encoding="utf8",
    )
    monkeypatch.setenv("GODOT_SIGHT_GODOT_PATH", sys.executable)
    monkeypatch.setenv("GODOT_SIGHT_GODOT_ARGS", str(fake_godot))


def test_run_starts_process_and_records_pid_run_id(tmp_path, monkeypatch) -> None:
    configure_fake_godot(tmp_path, monkeypatch)

    _, response = run_cli(
        ["run", "--project", str(MINIMAL_PROJECT), "--scene", "res://main.tscn", "--json"],
        monkeypatch,
    )

    assert response["status"] == "success"
    assert response["data"]["process"]["running"] is True
    assert response["data"]["process"]["pid"] > 0
    assert response["data"]["process"]["run_id"]
    assert Path(response["data"]["logs"]["path"]).exists()

    run_cli(["stop", "--project", str(MINIMAL_PROJECT), "--json"], monkeypatch)


def test_stop_terminates_process(tmp_path, monkeypatch) -> None:
    configure_fake_godot(tmp_path, monkeypatch)
    _, run_response = run_cli(
        ["run", "--project", str(MINIMAL_PROJECT), "--scene", "res://main.tscn", "--json"],
        monkeypatch,
    )

    _, stop_response = run_cli(["stop", "--project", str(MINIMAL_PROJECT), "--json"], monkeypatch)

    assert stop_response["status"] == "success"
    assert stop_response["data"]["process"]["running"] is False
    assert stop_response["data"]["process"]["pid"] == run_response["data"]["process"]["pid"]


def test_double_stop_is_safe(monkeypatch) -> None:
    _, response = run_cli(["stop", "--project", str(MINIMAL_PROJECT), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["data"]["process"]["running"] is False
    assert response["warnings"]


def test_runtime_state_reports_not_available_when_no_managed_process(monkeypatch, tmp_path) -> None:
    # Use a fresh project dir so no leftover runtime.json from earlier tests.
    project = tmp_path / "empty_project"
    project.mkdir()
    (project / "project.godot").write_text("config_version=5\n", encoding="utf8")

    _, response = run_cli(
        ["runtime-state", "--project", str(project), "--json"],
        monkeypatch,
    )

    assert response["status"] == "not_available"
    assert response["data"]["process"]["running"] is False
    assert response["data"]["process"]["pid"] is None
    assert response["warnings"], "Should warn there is no managed process"


def test_runtime_state_returns_running_when_pid_alive(tmp_path, monkeypatch) -> None:
    configure_fake_godot(tmp_path, monkeypatch)
    _, run_response = run_cli(
        ["run", "--project", str(MINIMAL_PROJECT), "--scene", "res://main.tscn", "--json"],
        monkeypatch,
    )
    assert run_response["status"] == "success"
    expected_pid = run_response["data"]["process"]["pid"]
    expected_run_id = run_response["data"]["process"]["run_id"]

    try:
        _, state = run_cli(
            ["runtime-state", "--project", str(MINIMAL_PROJECT), "--json"],
            monkeypatch,
        )
        assert state["status"] == "success"
        assert state["data"]["process"]["running"] is True
        assert state["data"]["process"]["pid"] == expected_pid
        assert state["data"]["process"]["run_id"] == expected_run_id
        assert state["data"]["logs"]["path"], "logs_path should round-trip"
    finally:
        run_cli(["stop", "--project", str(MINIMAL_PROJECT), "--json"], monkeypatch)


def test_runtime_state_warns_on_stale_pid(monkeypatch, tmp_path) -> None:
    import json as _json

    project = tmp_path / "stale_project"
    project.mkdir()
    (project / "project.godot").write_text("config_version=5\n", encoding="utf8")
    state_dir = project / ".godot_sight"
    state_dir.mkdir()
    # PID 0 is never a real process on any supported platform; treat as dead.
    runtime_state = {
        "pid": 0,
        "run_id": "stale",
        "started_at": "2026-01-01T00:00:00+00:00",
        "project_path": str(project),
        "scene": "res://main.tscn",
        "logs_path": str(project / ".godot_sight" / "runs" / "stale" / "logs.txt"),
        "command": ["godot"],
    }
    (state_dir / "runtime.json").write_text(_json.dumps(runtime_state), encoding="utf8")

    _, response = run_cli(
        ["runtime-state", "--project", str(project), "--json"],
        monkeypatch,
    )

    assert response["status"] == "success"
    assert response["data"]["process"]["running"] is False
    assert response["data"]["process"]["pid"] == 0
    assert response["data"]["process"]["run_id"] == "stale"
    assert response["warnings"], "Should warn the recorded PID is stale"
    assert any("stale" in w.lower() or "no such" in w.lower() for w in response["warnings"])


def test_runtime_state_handles_corrupt_state_file(monkeypatch, tmp_path) -> None:
    project = tmp_path / "corrupt_project"
    project.mkdir()
    (project / "project.godot").write_text("config_version=5\n", encoding="utf8")
    state_dir = project / ".godot_sight"
    state_dir.mkdir()
    (state_dir / "runtime.json").write_text("{ this is not valid json", encoding="utf8")

    _, response = run_cli(
        ["runtime-state", "--project", str(project), "--json"],
        monkeypatch,
    )

    assert response["status"] == "failed"
    assert response["errors"]
    assert response["errors"][0]["category"] == "process_error"
