from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]


def write_run_artifacts(
    run_dir: Path,
    project_dir: Path,
    *,
    result_payload_key: str,
    result: dict,
    errors: list[dict],
    log_header: list[str],
    unmanaged_message: str,
    logs_text: str | None = None,
) -> None:
    payload = {
        result_payload_key: result,
        "errors": errors,
    }
    (run_dir / "result.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str),
        encoding="utf8",
    )
    if logs_text is None:
        logs_text = capture_runtime_logs_tail(
            project_dir,
            header=log_header,
            unmanaged_message=unmanaged_message,
        )
    (run_dir / "logs.txt").write_text(logs_text, encoding="utf8")


def capture_runtime_logs_tail(
    project_dir: Path,
    *,
    header: list[str],
    unmanaged_message: str,
    max_lines: int = 200,
) -> str:
    state_file = project_dir / ".godot_sight" / "runtime.json"
    if not state_file.exists():
        return "\n".join(header + [unmanaged_message, ""]) + "\n"
    try:
        state = json.loads(state_file.read_text(encoding="utf8"))
    except (OSError, json.JSONDecodeError) as exc:
        return "\n".join(header + [f"(Failed to read runtime.json: {exc})", ""]) + "\n"
    logs_path = state.get("logs_path")
    if not logs_path:
        return "\n".join(header + ["(runtime.json has no logs_path field)", ""]) + "\n"
    source = Path(logs_path)
    if not source.exists():
        return "\n".join(header + [f"(logs file not found: {source})", ""]) + "\n"
    try:
        lines = source.read_text(encoding="utf8", errors="replace").splitlines()
    except OSError as exc:
        return "\n".join(header + [f"(Failed to read managed logs at {source}: {exc})", ""]) + "\n"
    tail = lines[-max_lines:]
    header_with_source = [*header, f"# Source: {source}", f"# Lines: {len(tail)} (tail of {len(lines)})", ""]
    return "\n".join(header_with_source + tail) + "\n"


def write_command_report(
    report_path: Path,
    project_dir: Path,
    *,
    command: str,
    status: str,
    scene: str,
    summary: str,
    failure_message: str,
    success_action: str,
    failure_action: str,
    evidence_lines: list[str] | None = None,
) -> None:
    evidence = evidence_lines or [f"Report path: {report_path}"]
    report_path.write_text(
        "\n".join(
            [
                "# Godot Sight Failure Report",
                "",
                f"Status: {status}",
                f"Command: {command}",
                f"Run ID: {report_path.parent.name}",
                f"Project: {project_dir}",
                f"Scene: {scene}",
                "",
                "## Summary",
                summary,
                "",
                "## Failure",
                failure_message if status != "success" else "No failure.",
                "",
                "## Evidence",
                *evidence,
                "",
                "## Likely Causes",
                "See errors in result.json for details.",
                "",
                "## Suggested Next Actions",
                failure_action if status != "success" else success_action,
                "",
                "## Raw Paths",
                str(report_path.parent),
                "",
            ]
        ),
        encoding="utf8",
    )
