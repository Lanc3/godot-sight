from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from .doctor import discover_godot
from .project_info import run_project_info


def run_verify(project_path: str, timeout_ms: int = 5000) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    command = {
        "command": "verify",
        "project": str(project_dir),
        "timeout_ms": timeout_ms,
    }

    project_info = run_project_info(str(project_dir))
    if project_info["status"] != "success":
        result = {
            **project_info,
            "command": "verify",
            "data": {"project": {"path": str(project_dir)}},
        }
        return write_report(project_dir, command, result, logs="")

    godot = discover_godot(timeout_ms=timeout_ms)
    logs = ""
    warnings = []

    if godot["available"]:
        external = run_godot_check(godot["path"], project_dir, timeout_ms)
        logs = external["logs"]
        if external["status"] == "timeout":
            result = build_result(
                project_dir=project_dir,
                status="timeout",
                errors=[
                    {
                        "category": "timeout",
                        "message": f"Godot verification timed out after {timeout_ms}ms.",
                        "suggested_next_action": "Increase --timeout-ms or inspect the project startup path for hangs.",
                    }
                ],
                warnings=warnings,
                script_count=count_scripts(project_dir),
                godot_path=godot["path"],
                static_checks=False,
            )
            return write_report(project_dir, command, result, logs=logs)

        # Godot exits 0 even when scripts have parse errors — its stderr does
        # contain the diagnostic, but the exit code is unreliable. Always scan
        # logs for parse / script errors regardless of exit code.
        log_errors = classify_log_errors(logs)

        if external["status"] == "failed" or log_errors:
            errors = log_errors or [
                {
                    "category": "process_error",
                    "message": "Godot verification exited with a non-zero status.",
                    "suggested_next_action": "Inspect logs.txt in the generated report directory.",
                }
            ]
            result = build_result(
                project_dir=project_dir,
                status="failed",
                errors=errors,
                warnings=warnings,
                script_count=count_scripts(project_dir),
                godot_path=godot["path"],
                static_checks=False,
            )
            return write_report(project_dir, command, result, logs=logs)

        result = build_result(
            project_dir=project_dir,
            status="success",
            errors=[],
            warnings=warnings,
            script_count=count_scripts(project_dir),
            godot_path=godot["path"],
            static_checks=False,
        )
        return write_report(project_dir, command, result, logs=logs)
    else:
        warnings.append("Godot executable not available; static script checks were used.")

    static_errors = check_scripts(project_dir)
    result = build_result(
        project_dir=project_dir,
        status="failed" if static_errors else "success",
        errors=static_errors,
        warnings=warnings,
        script_count=count_scripts(project_dir),
        godot_path=godot["path"],
        static_checks=True,
    )
    return write_report(project_dir, command, result, logs=logs)


def run_godot_check(godot_path: str, project_dir: Path, timeout_ms: int) -> dict:
    extra_args = os.environ.get("GODOT_SIGHT_GODOT_ARGS")
    args = [godot_path, *shlex.split(extra_args, posix=os.name != "nt")] if extra_args else [
        godot_path,
        "--headless",
        "--path",
        str(project_dir),
        "--quit",
    ]

    try:
        completed = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            timeout=max(timeout_ms / 1000, 0.001),
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "timeout",
            "logs": "\n".join(part for part in [exc.stdout or "", exc.stderr or ""] if part),
        }

    logs = "\n".join(part for part in [completed.stdout, completed.stderr] if part)
    return {"status": "success" if completed.returncode == 0 else "failed", "logs": logs}


def check_scripts(project_dir: Path) -> list[dict]:
    errors = []
    for script in sorted(project_dir.glob("**/*.gd")):
        lines = script.read_text(encoding="utf8").splitlines()
        for index, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.endswith("="):
                errors.append(
                    {
                        "category": "parse_error",
                        "message": "Expected expression after assignment.",
                        "file": str(script),
                        "line": index,
                        "suggested_next_action": "Complete the assignment expression or remove the incomplete statement.",
                    }
                )
            if stripped.startswith("func ") and "(" in stripped and ")" not in stripped:
                errors.append(
                    {
                        "category": "parse_error",
                        "message": "Expected ')' in function declaration.",
                        "file": str(script),
                        "line": index,
                        "suggested_next_action": "Close the function parameter list.",
                    }
                )
    return errors


def classify_log_errors(logs: str) -> list[dict]:
    """Parse Godot stderr / stdout for SCRIPT ERROR / Parse Error diagnostics.

    Godot's headless output has the form:

        SCRIPT ERROR: Parse Error: Expected expression after "=".
           at: GDScript::reload (res://scripts/broken.gd:4)
        ERROR: Failed to load script "res://scripts/broken.gd" ...

    This function pairs each SCRIPT ERROR / ERROR line with the next `at:` line
    that follows so the structured error carries both message and file:line.
    """
    errors: list[dict] = []
    lines = logs.splitlines()
    at_pattern = re.compile(r"\(([^()]+):(\d+)\)\s*$")
    res_path_pattern = re.compile(r'res://[^\s"\']+')

    for index, line in enumerate(lines):
        stripped = line.strip()
        lower = stripped.lower()
        is_parse_error = "parse error" in lower or "parse_error" in lower
        is_script_error = stripped.startswith("SCRIPT ERROR:") or stripped.startswith("USER SCRIPT ERROR:")
        is_general_error = stripped.startswith("ERROR:") and "error" in lower

        if not (is_parse_error or is_script_error or is_general_error):
            continue

        category = "parse_error" if (is_parse_error or is_script_error) else "process_error"

        file_hint: str | None = None
        line_hint: int | None = None
        for lookahead in lines[index + 1 : index + 4]:
            la = lookahead.strip()
            if la.startswith("at:") or la.startswith("At:") or la.startswith("AT:"):
                match = at_pattern.search(la)
                if match:
                    file_hint = match.group(1).strip()
                    try:
                        line_hint = int(match.group(2))
                    except ValueError:
                        line_hint = None
                    break
            res_match = res_path_pattern.search(la)
            if res_match and file_hint is None:
                file_hint = res_match.group(0)

        if file_hint is None:
            res_match = res_path_pattern.search(stripped)
            if res_match:
                file_hint = res_match.group(0)

        error: dict[str, Any] = {
            "category": category,
            "message": stripped,
            "suggested_next_action": "Inspect the referenced Godot error and rerun verification.",
        }
        if file_hint:
            error["file"] = file_hint
        if line_hint is not None:
            error["line"] = line_hint
        errors.append(error)

    return errors


def count_scripts(project_dir: Path) -> int:
    return sum(1 for _ in project_dir.glob("**/*.gd"))


def build_result(
    *,
    project_dir: Path,
    status: str,
    errors: list[dict],
    warnings: list[str],
    script_count: int,
    godot_path: str | None,
    static_checks: bool,
) -> dict:
    return {
        "status": status,
        "command": "verify",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "summary": {
                "script_count": script_count,
                "static_checks": static_checks,
                "godot_executable": godot_path,
            },
        },
        "errors": errors,
        "warnings": warnings,
        "evidence": {},
    }


def write_report(project_dir: Path, command: dict, result: dict, logs: str) -> dict:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    run_dir = project_dir / ".godot_sight" / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    command_file = run_dir / "command.json"
    result_file = run_dir / "result.json"
    logs_file = run_dir / "logs.txt"
    report_file = run_dir / "report.md"

    result["evidence"].update(
        {
            "run_id": run_id,
            "run_dir": str(run_dir),
            "command_file": str(command_file),
            "result_file": str(result_file),
            "logs_file": str(logs_file),
            "report_file": str(report_file),
        }
    )

    command_file.write_text(json.dumps(command, indent=2, sort_keys=True), encoding="utf8")
    result_file.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf8")
    logs_file.write_text(logs, encoding="utf8")
    report_file.write_text(render_report(result), encoding="utf8")
    return result


def render_report(result: dict) -> str:
    first_error = result["errors"][0] if result["errors"] else None
    failure = first_error["message"] if first_error else "No failure."
    return "\n".join(
        [
            "# Godot Sight Failure Report",
            "",
            f"Status: {result['status']}",
            f"Command: {result['command']}",
            f"Run ID: {result['evidence'].get('run_id')}",
            f"Project: {result['data']['project']['path']}",
            "Scene:",
            "",
            "## Summary",
            f"Verified {result['data'].get('summary', {}).get('script_count', 0)} script(s).",
            "",
            "## Failure",
            failure,
            "",
            "## Evidence",
            f"Result file: {result['evidence'].get('result_file')}",
            f"Logs file: {result['evidence'].get('logs_file')}",
            "",
            "## Likely Causes",
            "See structured errors in result.json.",
            "",
            "## Suggested Next Actions",
            first_error.get("suggested_next_action", "No action needed.") if first_error else "No action needed.",
            "",
            "## Raw Paths",
            result["evidence"].get("run_dir", ""),
            "",
        ]
    )
