from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .bridge import call_bridge_method


def run_input(
    project_path: str,
    action: str,
    duration_ms: int,
    host: str = "127.0.0.1",
    port: int = 8765,
    timeout_ms: int = 5000,
) -> dict:
    project_dir = Path(project_path).expanduser().resolve()
    params = {"action": action, "duration_ms": duration_ms}
    rpc_response, rpc_error = call_bridge_method(
        host=host,
        port=port,
        method="input.action",
        params=params,
        timeout_ms=timeout_ms,
    )

    run_dir = project_dir / ".godot_sight" / "runs" / new_run_id()
    run_dir.mkdir(parents=True, exist_ok=True)
    trace_file = run_dir / "input_trace.json"

    if rpc_error:
        result = envelope(
            status="not_available",
            project_dir=project_dir,
            host=host,
            port=port,
            input_data=params,
            errors=[rpc_error],
            evidence={"trace_file": str(trace_file), "run_dir": str(run_dir)},
        )
        write_trace(trace_file, result, rpc_response)
        return result

    status = "success" if rpc_response and rpc_response.get("status") == "success" else "failed"
    input_data = dict(params)
    if rpc_response:
        input_data.update(rpc_response.get("data", {}))

    result = envelope(
        status=status,
        project_dir=project_dir,
        host=host,
        port=port,
        input_data=input_data,
        errors=[] if status == "success" else (rpc_response or {}).get("errors", []),
        evidence={"trace_file": str(trace_file), "run_dir": str(run_dir)},
    )
    write_trace(trace_file, result, rpc_response)
    return result


def write_trace(trace_file: Path, result: dict, rpc_response: dict | None) -> None:
    trace_file.write_text(
        json.dumps(
            {
                "command": "input",
                "status": result["status"],
                "input": result["data"]["input"],
                "errors": result["errors"],
                "bridge_response": rpc_response,
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf8",
    )


def envelope(
    *,
    status: str,
    project_dir: Path,
    host: str,
    port: int,
    input_data: dict,
    errors: list[dict],
    evidence: dict,
) -> dict:
    return {
        "status": status,
        "command": "input",
        "duration_ms": 0,
        "data": {
            "project": {"path": str(project_dir)},
            "bridge": {"host": "127.0.0.1" if host == "localhost" else host, "port": port},
            "input": input_data,
        },
        "errors": errors,
        "warnings": [],
        "evidence": evidence,
    }


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
