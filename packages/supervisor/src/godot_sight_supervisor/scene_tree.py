from __future__ import annotations

from pathlib import Path
from typing import Any

from .bridge import call_bridge_method


def run_scene_tree(project_path: str, host: str = "127.0.0.1", port: int = 8765, timeout_ms: int = 5000) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    rpc_response, rpc_error = call_bridge_method(
        host=host,
        port=port,
        method="scene_tree.get",
        params={},
        timeout_ms=timeout_ms,
    )

    if rpc_error:
        return envelope(
            status="not_available",
            project_dir=project_dir,
            host=host,
            port=port,
            scene_tree=None,
            errors=[rpc_error],
        )

    if rpc_response is None or rpc_response.get("status") != "success":
        return envelope(
            status="failed",
            project_dir=project_dir,
            host=host,
            port=port,
            scene_tree=None,
            errors=(rpc_response or {}).get("errors") or [
                {
                    "category": "runtime_error",
                    "message": "Bridge scene_tree.get request failed.",
                    "suggested_next_action": "Inspect bridge logs and retry scene tree inspection.",
                }
            ],
        )

    root = rpc_response.get("data", {}).get("root")
    validation_errors = validate_scene_tree(root)
    if validation_errors:
        return envelope(
            status="failed",
            project_dir=project_dir,
            host=host,
            port=port,
            scene_tree={"root": root},
            errors=validation_errors,
        )

    return envelope(
        status="success",
        project_dir=project_dir,
        host=host,
        port=port,
        scene_tree={"root": root},
        errors=[],
    )


def validate_scene_tree(root: Any) -> list[dict]:
    if not isinstance(root, dict):
        return [
            {
                "category": "parse_error",
                "message": "Scene tree response must include a root object.",
                "suggested_next_action": "Update the bridge scene tree serializer.",
            }
        ]
    return validate_node(root)


def validate_node(node: dict) -> list[dict]:
    errors = []
    for key in ("name", "type", "path"):
        if not isinstance(node.get(key), str) or not node.get(key):
            errors.append(
                {
                    "category": "parse_error",
                    "message": f"Scene tree node is missing `{key}`.",
                    "node_path": node.get("path"),
                    "suggested_next_action": "Update the bridge scene tree serializer to include node path, type, and name.",
                }
            )
    children = node.get("children", [])
    if not isinstance(children, list):
        errors.append(
            {
                "category": "parse_error",
                "message": "Scene tree node children must be a list.",
                "node_path": node.get("path"),
                "suggested_next_action": "Return an empty list when a node has no children.",
            }
        )
        return errors
    for child in children:
        if isinstance(child, dict):
            errors.extend(validate_node(child))
        else:
            errors.append(
                {
                    "category": "parse_error",
                    "message": "Scene tree child must be an object.",
                    "suggested_next_action": "Update the bridge scene tree serializer.",
                }
            )
    return errors


def envelope(
    *,
    status: str,
    project_dir: Path,
    host: str,
    port: int,
    scene_tree: dict | None,
    errors: list[dict],
) -> dict:
    return {
        "status": status,
        "command": "scene-tree",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "bridge": {"host": "127.0.0.1" if host == "localhost" else host, "port": port},
            "scene_tree": scene_tree,
        },
        "errors": errors,
        "warnings": [],
        "evidence": {"localhost_only": True},
    }
