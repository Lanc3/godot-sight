from __future__ import annotations

from pathlib import Path


def run_project_info(project_path: str) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    project_file = project_dir / "project.godot"

    if not project_file.exists():
        return {
            "status": "misconfigured",
            "command": "project-info",
            "duration_ms": 0,
            "data": {"project": {"path": str(project_dir), "exists": project_dir.exists()}},
            "errors": [
                {
                    "category": "process_error",
                    "message": f"Missing project.godot at {project_file}",
                    "file": str(project_file),
                    "suggested_next_action": "Pass --project a directory containing a Godot project.godot file.",
                }
            ],
            "warnings": [],
            "evidence": {"checked_path": str(project_file)},
        }

    parsed = parse_project_file(project_file)
    application = parsed["sections"].get("application", {})
    rendering = parsed["sections"].get("rendering", {})

    return {
        "status": "success",
        "command": "project-info",
        "duration_ms": 0,
        "data": {
            "project": {
                "path": str(project_dir),
                "project_file": str(project_file),
                "name": application.get("config/name"),
                "main_scene": application.get("run/main_scene"),
                "config_version": parsed["root"].get("config_version"),
            },
            "rendering": {
                "renderer": rendering.get("renderer/rendering_method"),
                "driver": rendering.get("renderer/rendering_driver"),
            },
        },
        "errors": [],
        "warnings": [],
        "evidence": {"project_file": str(project_file)},
    }


def parse_project_file(project_file: Path) -> dict:
    root: dict[str, str | None] = {}
    sections: dict[str, dict[str, str | None]] = {}
    current_section: str | None = None

    for raw_line in project_file.read_text(encoding="utf8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current_section = line[1:-1]
            sections.setdefault(current_section, {})
            continue
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        target = root if current_section is None else sections.setdefault(current_section, {})
        target[key.strip()] = clean_value(value)

    return {"root": root, "sections": sections}


def clean_value(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] == '"':
        return stripped[1:-1]
    return stripped
