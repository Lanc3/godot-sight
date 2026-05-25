import json
from pathlib import Path

from godot_sight_supervisor.cli import main


def run_cli(args: list[str], monkeypatch) -> tuple[int, dict]:
    captured: list[str] = []
    monkeypatch.setattr("builtins.print", lambda value: captured.append(value))

    exit_code = main(args)

    assert captured, "CLI should print a JSON response"
    return exit_code, json.loads(captured[0])


def write_log(project: Path, run_id: str, content: str) -> Path:
    run_dir = project / ".godot_sight" / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    log_file = run_dir / "logs.txt"
    log_file.write_text(content, encoding="utf8")
    return log_file


def test_logs_command_returns_recent_logs(tmp_path, monkeypatch) -> None:
    project = tmp_path / "project"
    write_log(project, "30000101T000000Z-recent", "line one\nline two\n")

    _, response = run_cli(["logs", "--project", str(project), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["data"]["recent"] == ["line one", "line two"]
    assert response["data"]["logs"]["path"].endswith("logs.txt")


def test_log_error_classifier_extracts_file_and_line(tmp_path, monkeypatch) -> None:
    project = tmp_path / "project"
    write_log(
        project,
        "30000101T000001Z-error",
        "SCRIPT ERROR: Parse Error: Expected expression.\n          at: res://scripts/broken.gd:4\n",
    )

    _, response = run_cli(["logs", "--project", str(project), "--json"], monkeypatch)

    assert response["errors"][0]["category"] == "parse_error"
    assert response["errors"][0]["file"] == "res://scripts/broken.gd"
    assert response["errors"][0]["line"] == 4
    assert "Expected expression" in response["errors"][0]["message"]
    assert "Log Excerpt" in Path(response["evidence"]["report_file"]).read_text(encoding="utf8")


def test_empty_logs_are_valid(tmp_path, monkeypatch) -> None:
    project = tmp_path / "project"
    write_log(project, "30000101T000002Z-empty", "")

    _, response = run_cli(["logs", "--project", str(project), "--json"], monkeypatch)

    assert response["status"] == "success"
    assert response["data"]["recent"] == []
    assert response["errors"] == []
