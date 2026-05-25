import json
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


def test_valid_project_godot_is_parsed(monkeypatch) -> None:
    _, response = run_cli(["project-info", "--project", str(MINIMAL_PROJECT), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["command"] == "project-info"
    assert response["data"]["project"]["name"] == "Minimal Sight Project"
    assert response["data"]["project"]["path"] == str(MINIMAL_PROJECT.resolve())


def test_missing_project_godot_returns_misconfigured(tmp_path, monkeypatch) -> None:
    _, response = run_cli(["project-info", "--project", str(tmp_path), "--json"], monkeypatch)

    assert response["status"] == "misconfigured"
    assert response["errors"][0]["category"] == "process_error"
    assert "project.godot" in response["errors"][0]["message"]


def test_main_scene_and_rendering_hints_are_discovered(monkeypatch) -> None:
    _, response = run_cli(["project-info", "--project", str(MINIMAL_PROJECT), "--json"], monkeypatch)

    assert response["data"]["project"]["main_scene"] == "res://main.tscn"
    assert response["data"]["rendering"]["renderer"] == "gl_compatibility"


def test_multiline_godot_values_do_not_break_metadata_parser(tmp_path, monkeypatch) -> None:
    (tmp_path / "project.godot").write_text(
        "\n".join(
            [
                "config_version=5",
                "",
                "[application]",
                'config/name="Multiline Project"',
                'run/main_scene="res://main.tscn"',
                "",
                "[input]",
                "ui_accept={",
                '"deadzone": 0.5,',
                '"events": []',
                "}",
            ]
        ),
        encoding="utf8",
    )

    _, response = run_cli(["project-info", "--project", str(tmp_path), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["data"]["project"]["name"] == "Multiline Project"
