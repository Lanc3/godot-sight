from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


GODOT_PATH_ENV = "GODOT_SIGHT_GODOT_PATH"
GODOT_CANDIDATES = ("godot", "godot4", "godot3", "Godot")


def run_doctor(timeout_ms: int = 5000) -> dict:
    godot = discover_godot(timeout_ms=timeout_ms)
    node = discover_node(timeout_ms=timeout_ms)
    errors = []

    if not godot["available"]:
        errors.append(
            {
                "category": "missing_dependency",
                "message": "Godot executable was not found. Set GODOT_SIGHT_GODOT_PATH or add godot to PATH.",
                "suggested_next_action": "Install Godot 4.x or set GODOT_SIGHT_GODOT_PATH to the executable path.",
            }
        )

    return {
        "status": "success" if godot["available"] else "not_available",
        "command": "doctor",
        "duration_ms": 0,
        "data": {
            "os": {
                "name": platform.system(),
                "release": platform.release(),
                "machine": platform.machine(),
            },
            "python": {
                "version": platform.python_version(),
                "executable": sys.executable,
            },
            "node": node,
            "godot": {
                "available": godot["available"],
                "path": godot["path"],
                "version": godot["version"],
            },
        },
        "errors": errors,
        "warnings": [],
        "evidence": {
            "godot_path_source": godot["source"],
            "checked_godot_candidates": list(GODOT_CANDIDATES),
        },
    }


def discover_godot(timeout_ms: int) -> dict:
    configured = os.environ.get(GODOT_PATH_ENV)
    if configured:
        path = Path(configured)
        if path.exists():
            return {
                "available": True,
                "path": str(path),
                "version": read_version(str(path), timeout_ms=timeout_ms),
                "source": GODOT_PATH_ENV,
            }
        return {"available": False, "path": configured, "version": None, "source": GODOT_PATH_ENV}

    for candidate in GODOT_CANDIDATES:
        found = shutil.which(candidate)
        if found:
            return {
                "available": True,
                "path": found,
                "version": read_version(found, timeout_ms=timeout_ms),
                "source": "PATH",
            }

    return {"available": False, "path": None, "version": None, "source": "PATH"}


def discover_node(timeout_ms: int) -> dict:
    node = shutil.which("node")
    if not node:
        return {"available": False, "path": None, "version": None}

    return {"available": True, "path": node, "version": read_version(node, timeout_ms=timeout_ms)}


def read_version(executable: str, timeout_ms: int) -> str | None:
    try:
        completed = subprocess.run(
            [executable, "--version"],
            check=False,
            capture_output=True,
            text=True,
            timeout=max(timeout_ms / 1000, 0.001),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None

    output = (completed.stdout or completed.stderr).strip()
    return output.splitlines()[0] if output else None
