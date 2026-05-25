from __future__ import annotations

import json
import os
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .doctor import discover_godot
from .project_info import run_project_info


def run_project(project_path: str, scene: str, timeout_ms: int = 5000) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    project_info = run_project_info(str(project_dir))
    if project_info["status"] != "success":
        return {
            **project_info,
            "command": "run",
            "data": {"project": {"path": str(project_dir)}, "process": {"running": False}},
        }

    godot = discover_godot(timeout_ms=timeout_ms)
    if not godot["available"]:
        return envelope(
            status="not_available",
            command="run",
            project_dir=project_dir,
            process={"running": False, "pid": None, "run_id": None},
            logs_path=None,
            errors=[
                {
                    "category": "missing_dependency",
                    "message": "Godot executable was not found. Cannot launch project.",
                    "suggested_next_action": "Install Godot or set GODOT_SIGHT_GODOT_PATH.",
                }
            ],
        )

    run_id = new_run_id()
    run_dir = project_dir / ".godot_sight" / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    logs_path = run_dir / "logs.txt"
    args = build_run_args(godot["path"], project_dir, scene)

    log_handle = logs_path.open("w", encoding="utf8")
    try:
        process = subprocess.Popen(args, stdout=log_handle, stderr=subprocess.STDOUT, text=True)
    except OSError as exc:
        log_handle.close()
        return envelope(
            status="failed",
            command="run",
            project_dir=project_dir,
            process={"running": False, "pid": None, "run_id": run_id},
            logs_path=str(logs_path),
            errors=[
                {
                    "category": "process_error",
                    "message": str(exc),
                    "suggested_next_action": "Check the configured Godot executable path.",
                }
            ],
        )
    finally:
        log_handle.close()

    time.sleep(min(timeout_ms / 1000, 0.05))
    if process.poll() is not None:
        return envelope(
            status="failed",
            command="run",
            project_dir=project_dir,
            process={"running": False, "pid": process.pid, "run_id": run_id},
            logs_path=str(logs_path),
            errors=[
                {
                    "category": "process_error",
                    "message": f"Godot process exited early with code {process.returncode}.",
                    "suggested_next_action": "Inspect the run logs for startup errors.",
                }
            ],
        )

    started_at = datetime.now(timezone.utc).isoformat()
    state = {
        "pid": process.pid,
        "run_id": run_id,
        "started_at": started_at,
        "project_path": str(project_dir),
        "scene": scene,
        "logs_path": str(logs_path),
        "command": args,
    }
    runtime_state_file(project_dir).write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf8")

    return envelope(
        status="success",
        command="run",
        project_dir=project_dir,
        process={"running": True, "pid": process.pid, "run_id": run_id, "started_at": started_at},
        logs_path=str(logs_path),
        evidence={"runtime_state_file": str(runtime_state_file(project_dir)), "run_dir": str(run_dir)},
    )


def read_runtime_state(project_path: str) -> dict:
    """Inspect the current managed Godot process.

    Reads ``.godot_sight/runtime.json`` (written by :func:`run_project`) and
    verifies the recorded PID is still alive. Returns ``not_available`` when no
    managed process is recorded; ``success`` with ``process.running=False`` and
    a warning when the recorded PID has exited (stale state); ``success`` with
    ``process.running=True`` when the process is still active.
    """
    project_dir = Path(project_path).expanduser().resolve()
    state_file = runtime_state_file(project_dir)

    if not state_file.exists():
        return envelope(
            status="not_available",
            command="runtime-state",
            project_dir=project_dir,
            process={"running": False, "pid": None, "run_id": None},
            logs_path=None,
            warnings=[
                "No managed Godot process is recorded. Run `godot-sight run` to launch one.",
            ],
            evidence={"runtime_state_file": str(state_file)},
        )

    try:
        state = json.loads(state_file.read_text(encoding="utf8"))
    except (OSError, json.JSONDecodeError) as exc:
        return envelope(
            status="failed",
            command="runtime-state",
            project_dir=project_dir,
            process={"running": False, "pid": None, "run_id": None},
            logs_path=None,
            errors=[
                {
                    "category": "process_error",
                    "message": f"Failed to read runtime state file: {exc}",
                    "suggested_next_action": "Stop the project, delete .godot_sight/runtime.json, and re-run.",
                }
            ],
            evidence={"runtime_state_file": str(state_file)},
        )

    pid_value = state.get("pid")
    alive = pid_value is not None and is_pid_alive(int(pid_value))
    process_info = {
        "running": alive,
        "pid": pid_value,
        "run_id": state.get("run_id"),
        "started_at": state.get("started_at"),
        "scene": state.get("scene"),
    }

    warnings: list[str] = []
    if not alive and pid_value is not None:
        warnings.append(
            f"Runtime state references PID {pid_value} but no such process is alive. "
            "The game likely exited; run `godot-sight stop` to clear the stale state file."
        )

    logs_path = state.get("logs_path")
    run_dir = str(Path(logs_path).parent) if logs_path else None

    return envelope(
        status="success",
        command="runtime-state",
        project_dir=project_dir,
        process=process_info,
        logs_path=logs_path,
        warnings=warnings,
        evidence={
            "runtime_state_file": str(state_file),
            "run_dir": run_dir,
        },
    )


def is_pid_alive(pid: int) -> bool:
    """Cross-platform liveness probe for a PID.

    On POSIX, sends signal 0 (existence check, never delivers). On Windows, we
    cannot use ``os.kill(pid, 0)`` because Python implements it via
    ``TerminateProcess`` and signal 0 would still kill the target; instead we
    shell out to ``tasklist`` which is safe and read-only.
    """
    if pid is None or int(pid) <= 0:
        return False
    pid = int(pid)
    if os.name == "nt":
        try:
            result = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"],
                capture_output=True,
                text=True,
                timeout=2,
            )
        except (subprocess.SubprocessError, OSError):
            return False
        out = (result.stdout or "").strip()
        if not out or "No tasks" in out:
            return False
        # CSV row format: "image.exe","<pid>","Console","1","KB"
        return f'"{pid}"' in out
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # PID exists but is owned by another user; treat as alive.
        return True
    except OSError:
        return False
    return True


def stop_project(project_path: str, timeout_ms: int = 5000) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    state_file = runtime_state_file(project_dir)
    warnings = []

    if not state_file.exists():
        warnings.append("No managed process state found; stop is already complete.")
        return envelope(
            status="success",
            command="stop",
            project_dir=project_dir,
            process={"running": False, "pid": None, "run_id": None},
            logs_path=None,
            warnings=warnings,
            evidence={"runtime_state_file": str(state_file)},
        )

    state = json.loads(state_file.read_text(encoding="utf8"))
    pid = int(state["pid"])
    terminate_process(pid, timeout_ms=timeout_ms)
    state_file.unlink(missing_ok=True)

    return envelope(
        status="success",
        command="stop",
        project_dir=project_dir,
        process={"running": False, "pid": pid, "run_id": state.get("run_id")},
        logs_path=state.get("logs_path"),
        evidence={"runtime_state_file": str(state_file), "run_dir": str(Path(state["logs_path"]).parent)},
    )


def build_run_args(godot_path: str, project_dir: Path, scene: str) -> list[str]:
    extra_args = os.environ.get("GODOT_SIGHT_GODOT_ARGS")
    if extra_args:
        return [godot_path, *shlex.split(extra_args, posix=os.name != "nt")]
    return [godot_path, "--path", str(project_dir), scene]


def terminate_process(pid: int, timeout_ms: int) -> None:
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            check=False,
            capture_output=True,
            text=True,
            timeout=max(timeout_ms / 1000, 0.001),
        )
        return

    import signal

    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return


def envelope(
    *,
    status: str,
    command: str,
    project_dir: Path,
    process: dict,
    logs_path: str | None,
    errors: list[dict] | None = None,
    warnings: list[str] | None = None,
    evidence: dict | None = None,
) -> dict:
    return {
        "status": status,
        "command": command,
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "process": process,
            "logs": {"path": logs_path},
        },
        "errors": errors or [],
        "warnings": warnings or [],
        "evidence": evidence or {},
    }


def runtime_state_file(project_dir: Path) -> Path:
    state_dir = project_dir / ".godot_sight"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / "runtime.json"


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
