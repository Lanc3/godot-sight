import json
import sys
from pathlib import Path

from godot_sight_supervisor.cli import main


ROOT = Path(__file__).resolve().parents[3]
MINIMAL_PROJECT = ROOT / "packages" / "examples" / "minimal_project"
BROKEN_PROJECT = ROOT / "packages" / "examples" / "broken_script_project"


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def test_verify_valid_fixture_passes(monkeypatch) -> None:
    monkeypatch.delenv("GODOT_SIGHT_GODOT_PATH", raising=False)

    _, response = run_cli(["verify", "--project", str(MINIMAL_PROJECT), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["command"] == "verify"
    assert response["data"]["project"]["path"] == str(MINIMAL_PROJECT.resolve())
    assert response["data"]["summary"]["script_count"] == 1
    assert Path(response["evidence"]["run_dir"]).exists()
    assert Path(response["evidence"]["result_file"]).exists()


def test_verify_broken_fixture_fails_with_file_line_evidence(monkeypatch) -> None:
    monkeypatch.delenv("GODOT_SIGHT_GODOT_PATH", raising=False)

    _, response = run_cli(["verify", "--project", str(BROKEN_PROJECT), "--json"], monkeypatch)

    assert response["status"] == "failed"
    assert response["errors"][0]["category"] == "parse_error"
    assert response["errors"][0]["file"].endswith("scripts\\broken.gd") or response["errors"][0]["file"].endswith("scripts/broken.gd")
    assert response["errors"][0]["line"] == 4
    assert "expected" in response["errors"][0]["message"].lower()
    assert Path(response["evidence"]["report_file"]).exists()


def test_verify_timeout_is_structured(tmp_path, monkeypatch) -> None:
    fake_godot = tmp_path / "fake_godot.py"
    fake_godot.write_text("import time\ntime.sleep(5)\n", encoding="utf8")
    monkeypatch.setenv("GODOT_SIGHT_GODOT_PATH", sys.executable)
    monkeypatch.setenv("GODOT_SIGHT_GODOT_ARGS", str(fake_godot))

    _, response = run_cli(
        ["verify", "--project", str(MINIMAL_PROJECT), "--timeout-ms", "10", "--json"],
        monkeypatch,
    )

    assert response["status"] == "timeout"
    assert response["errors"][0]["category"] == "timeout"
    assert response["errors"][0]["suggested_next_action"]


def test_verify_uses_successful_godot_result_without_static_fallback(tmp_path, monkeypatch) -> None:
    project = tmp_path / "project"
    scripts = project / "scripts"
    scripts.mkdir(parents=True)
    (project / "project.godot").write_text(
        'config_version=5\n\n[application]\nconfig/name="Fake Godot Project"\nrun/main_scene="res://main.tscn"\n',
        encoding="utf8",
    )
    (scripts / "placeholder.gd").write_text("extends Node\nvar placeholder =\n", encoding="utf8")
    fake_godot = tmp_path / "fake_godot.py"
    fake_godot.write_text("print('ok')\n", encoding="utf8")
    monkeypatch.setenv("GODOT_SIGHT_GODOT_PATH", sys.executable)
    monkeypatch.setenv("GODOT_SIGHT_GODOT_ARGS", str(fake_godot))

    _, response = run_cli(["verify", "--project", str(project), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["errors"] == []
