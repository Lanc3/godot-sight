from __future__ import annotations

import json
from pathlib import Path


def run_report_latest(project_path: str) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    report_file = find_latest_report(project_dir)

    if report_file is None:
        return {
            "status": "not_available",
            "command": "report latest",
            "duration_ms": 0,
            "data": {"project": {"path": str(project_dir)}, "report": None},
            "errors": [
                {
                    "category": "missing_dependency",
                    "message": "No Godot Sight report was found for this project.",
                    "suggested_next_action": "Run verify, playtest, screenshot, or logs to generate report evidence.",
                }
            ],
            "warnings": [],
            "evidence": {"runs_dir": str(project_dir / ".godot_sight" / "runs")},
        }

    run_dir = report_file.parent
    result_json = run_dir / "result.json"
    logs_file = run_dir / "logs.txt"
    screenshots = sorted(str(path) for path in (run_dir / "screenshots").glob("*") if path.is_file())
    result = read_json(result_json)
    suggested = suggested_next_action(result)

    return {
        "status": "success",
        "command": "report latest",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "report": {
                "run_id": run_dir.name,
                "markdown_path": str(report_file),
                "result_json_path": str(result_json) if result_json.exists() else None,
                "logs_path": str(logs_file) if logs_file.exists() else None,
                "screenshots": screenshots,
                "suggested_next_action": suggested,
            },
        },
        "errors": [],
        "warnings": [],
        "evidence": {"run_dir": str(run_dir), "report_file": str(report_file)},
    }


def find_latest_report(project_dir: Path) -> Path | None:
    runs_dir = project_dir / ".godot_sight" / "runs"
    if not runs_dir.exists():
        return None
    reports = [path for path in runs_dir.glob("*/report.md") if path.is_file()]
    return max(reports, key=lambda path: path.stat().st_mtime) if reports else None


def read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf8"))


def suggested_next_action(result: dict | None) -> str | None:
    if not result:
        return None
    errors = result.get("errors") or []
    if errors:
        return errors[0].get("suggested_next_action")
    return None
