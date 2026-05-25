from __future__ import annotations

import base64
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .bridge import call_bridge_method


def run_screenshot(project_path: str, host: str = "127.0.0.1", port: int = 8765, timeout_ms: int = 5000) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    rpc_response, rpc_error = call_bridge_method(
        host=host,
        port=port,
        method="screenshot.capture",
        params={},
        timeout_ms=timeout_ms,
    )

    if rpc_error:
        return envelope(
            status="not_available",
            project_dir=project_dir,
            host=host,
            port=port,
            screenshot=None,
            errors=[rpc_error],
            evidence={"localhost_only": True},
        )

    if rpc_response is None or rpc_response.get("status") != "success":
        return envelope(
            status="failed",
            project_dir=project_dir,
            host=host,
            port=port,
            screenshot=None,
            errors=(rpc_response or {}).get("errors") or [
                {
                    "category": "runtime_error",
                    "message": "Bridge screenshot.capture request failed.",
                    "suggested_next_action": "Inspect bridge logs and retry screenshot capture.",
                }
            ],
            evidence={"localhost_only": True},
        )

    data = rpc_response.get("data", {})
    try:
        image_bytes = base64.b64decode(data["image_base64"], validate=True)
    except (KeyError, ValueError) as exc:
        return envelope(
            status="failed",
            project_dir=project_dir,
            host=host,
            port=port,
            screenshot=None,
            errors=[
                {
                    "category": "parse_error",
                    "message": f"Screenshot response did not include valid base64 image data: {exc}",
                    "suggested_next_action": "Update the bridge screenshot serializer.",
                }
            ],
            evidence={"localhost_only": True},
        )

    run_dir = project_dir / ".godot_sight" / "runs" / new_run_id()
    screenshot_dir = run_dir / "screenshots"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    image_path = screenshot_dir / "screenshot.png"
    image_path.write_bytes(image_bytes)
    report_file = write_report(run_dir, project_dir, image_path)

    screenshot = {
        "path": str(image_path),
        "mime_type": data.get("mime_type", "image/png"),
        "width": data.get("width"),
        "height": data.get("height"),
    }

    return envelope(
        status="success",
        project_dir=project_dir,
        host=host,
        port=port,
        screenshot=screenshot,
        errors=[],
        evidence={
            "localhost_only": True,
            "run_dir": str(run_dir),
            "report_file": str(report_file),
        },
    )


def write_report(run_dir: Path, project_dir: Path, image_path: Path) -> Path:
    report_file = run_dir / "report.md"
    report_file.write_text(
        "\n".join(
            [
                "# Godot Sight Failure Report",
                "",
                "Status: success",
                "Command: screenshot",
                f"Run ID: {run_dir.name}",
                f"Project: {project_dir}",
                "Scene:",
                "",
                "## Summary",
                "Captured screenshot from runtime bridge.",
                "",
                "## Failure",
                "No failure.",
                "",
                "## Evidence",
                f"Screenshot: {image_path}",
                "",
                "## Likely Causes",
                "No failure.",
                "",
                "## Suggested Next Actions",
                "Inspect the screenshot artifact when visual evidence is needed.",
                "",
                "## Raw Paths",
                str(run_dir),
                "",
            ]
        ),
        encoding="utf8",
    )
    return report_file


def envelope(
    *,
    status: str,
    project_dir: Path,
    host: str,
    port: int,
    screenshot: dict | None,
    errors: list[dict],
    evidence: dict,
) -> dict:
    return {
        "status": status,
        "command": "screenshot",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "bridge": {"host": "127.0.0.1" if host == "localhost" else host, "port": port},
            "screenshot": screenshot,
        },
        "errors": errors,
        "warnings": [],
        "evidence": evidence,
    }


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
