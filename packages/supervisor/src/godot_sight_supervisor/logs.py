from __future__ import annotations

import json
import re
from pathlib import Path


GODOT_AT_RE = re.compile(r"at:\s+(?P<file>res://[^:\s]+):(?P<line>\d+)")


def run_logs(project_path: str, tail: int = 200) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    log_file = find_log_file(project_dir)

    if log_file is None:
        recent: list[str] = []
        errors: list[dict] = []
        report_file = None
    else:
        recent = read_tail(log_file, tail=tail)
        errors = classify_log_lines(recent)
        report_file = write_log_report(log_file.parent, project_dir, log_file, recent, errors)

    return {
        "status": "success",
        "command": "logs",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "logs": {"path": str(log_file) if log_file else None},
            "recent": recent,
        },
        "errors": errors,
        "warnings": [] if log_file else ["No logs found for this project."],
        "evidence": {
            "logs_file": str(log_file) if log_file else None,
            "report_file": str(report_file) if report_file else None,
        },
    }


def find_log_file(project_dir: Path) -> Path | None:
    candidates: list[Path] = []
    state_file = project_dir / ".godot_sight" / "runtime.json"
    if state_file.exists():
        state = json.loads(state_file.read_text(encoding="utf8"))
        log_file = Path(state.get("logs_path", ""))
        if log_file.exists():
            candidates.append(log_file)

    runs_dir = project_dir / ".godot_sight" / "runs"
    if not runs_dir.exists():
        return candidates[-1] if candidates else None

    candidates.extend(path for path in runs_dir.glob("*/logs.txt") if path.is_file())
    candidates = sorted(set(candidates), key=lambda path: path.parent.name)
    return candidates[-1] if candidates else None


def read_tail(log_file: Path, tail: int) -> list[str]:
    lines = log_file.read_text(encoding="utf8").splitlines()
    if tail <= 0:
        return []
    return lines[-tail:]


def classify_log_lines(lines: list[str]) -> list[dict]:
    errors: list[dict] = []
    pending_message: str | None = None

    for line in lines:
        lower = line.lower()
        if "script error" in lower or "parse error" in lower or "runtime error" in lower:
            pending_message = line.strip()
            continue

        match = GODOT_AT_RE.search(line)
        if match and pending_message:
            category = "parse_error" if "parse" in pending_message.lower() else "runtime_error"
            errors.append(
                {
                    "category": category,
                    "message": pending_message,
                    "file": match.group("file"),
                    "line": int(match.group("line")),
                    "suggested_next_action": "Open the referenced script line and rerun verification after fixing it.",
                }
            )
            pending_message = None

    if pending_message:
        errors.append(
            {
                "category": "runtime_error" if "runtime" in pending_message.lower() else "parse_error",
                "message": pending_message,
                "suggested_next_action": "Inspect the surrounding log lines for file and line details.",
            }
        )

    return errors


def write_log_report(
    run_dir: Path,
    project_dir: Path,
    log_file: Path,
    recent: list[str],
    errors: list[dict],
) -> Path:
    report_file = run_dir / "report.md"
    excerpt = "\n".join(recent[-20:])
    first_error = errors[0] if errors else None

    report_file.write_text(
        "\n".join(
            [
                "# Godot Sight Failure Report",
                "",
                f"Status: {'failed' if errors else 'success'}",
                "Command: logs",
                f"Run ID: {run_dir.name}",
                f"Project: {project_dir}",
                "Scene:",
                "",
                "## Summary",
                f"Read {len(recent)} recent log line(s).",
                "",
                "## Failure",
                first_error["message"] if first_error else "No failure.",
                "",
                "## Evidence",
                f"Logs file: {log_file}",
                "",
                "## Log Excerpt",
                "```text",
                excerpt,
                "```",
                "",
                "## Likely Causes",
                "See structured classified errors in the JSON response.",
                "",
                "## Suggested Next Actions",
                first_error.get("suggested_next_action", "No action needed.") if first_error else "No action needed.",
                "",
                "## Raw Paths",
                str(run_dir),
                "",
            ]
        ),
        encoding="utf8",
    )
    return report_file
