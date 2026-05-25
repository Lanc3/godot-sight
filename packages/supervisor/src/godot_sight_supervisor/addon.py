from __future__ import annotations

import shutil
from pathlib import Path


def install_addon(project_path: str) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    source = repo_root() / "packages" / "godot-addon" / "addons" / "godot_sight_bridge"
    destination = project_dir / "addons" / "godot_sight_bridge"

    if not source.exists():
        return {
            "status": "failed",
            "command": "install-addon",
            "duration_ms": 0,
            "data": {"project": {"path": str(project_dir)}, "addon": {"installed": False}},
            "errors": [
                {
                    "category": "missing_dependency",
                    "message": f"Addon source was not found at {source}",
                    "suggested_next_action": "Run this command from a complete Godot Sight checkout or installed package.",
                }
            ],
            "warnings": [],
            "evidence": {"source": str(source), "destination": str(destination)},
        }

    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, dirs_exist_ok=True)

    return {
        "status": "success",
        "command": "install-addon",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "addon": {"installed": True, "path": str(destination)},
        },
        "errors": [],
        "warnings": [],
        "evidence": {"source": str(source), "destination": str(destination)},
    }


def repo_root() -> Path:
    return Path(__file__).resolve().parents[4]
