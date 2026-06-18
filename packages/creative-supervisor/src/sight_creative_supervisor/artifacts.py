from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml


def project_root(project: str | Path) -> Path:
    return Path(project).expanduser().resolve()


def creative_sessions_dir(project: str | Path) -> Path:
    return project_root(project) / "design" / "creative_sessions"


def session_dir(project: str | Path, session_id: str) -> Path:
    return creative_sessions_dir(project) / session_id


def manifest_path(project: str | Path, session_id: str) -> Path:
    return session_dir(project, session_id) / "session.json"


def ensure_session_dirs(project: str | Path, session_id: str) -> Path:
    root = session_dir(project, session_id)
    for child in ("experiments", "handoffs", "evidence"):
        (root / child).mkdir(parents=True, exist_ok=True)
    return root


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf8")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf8"))


def write_yaml(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf8")


def latest_session_id(project: str | Path) -> str | None:
    root = creative_sessions_dir(project)
    if not root.exists():
        return None
    candidates = [path.name for path in root.iterdir() if (path / "session.json").exists()]
    return sorted(candidates)[-1] if candidates else None
