from __future__ import annotations

import json
import socket
from uuid import uuid4
from typing import Any


LOCALHOSTS = {"127.0.0.1", "localhost", "::1"}
REQUIRED_HANDSHAKE = {
    "type": str,
    "protocol_version": str,
    "project_name": str,
    "godot_version": str,
    "current_scene": str,
}


def run_bridge_ping(host: str = "127.0.0.1", port: int = 8765, timeout_ms: int = 5000) -> dict:
    if host not in LOCALHOSTS:
        return envelope(
            status="unsupported",
            host=host,
            port=port,
            connected=False,
            errors=[
                {
                    "category": "process_error",
                    "message": "Bridge connections are restricted to localhost by default.",
                    "suggested_next_action": "Use 127.0.0.1 unless remote bridge access has been explicitly enabled.",
                }
            ],
        )

    try:
        with socket.create_connection((host, port), timeout=max(timeout_ms / 1000, 0.001)) as connection:
            connection.settimeout(max(timeout_ms / 1000, 0.001))
            payload = read_line(connection)
    except OSError as exc:
        return envelope(
            status="not_available",
            host=host,
            port=port,
            connected=False,
            errors=[
                {
                    "category": "process_error",
                    "message": str(exc),
                    "suggested_next_action": "Launch the Godot project with the Godot Sight bridge enabled and retry.",
                }
            ],
        )

    try:
        handshake = json.loads(payload)
    except json.JSONDecodeError as exc:
        return envelope(
            status="failed",
            host=host,
            port=port,
            connected=True,
            errors=[
                {
                    "category": "parse_error",
                    "message": f"Bridge handshake was not valid JSON: {exc}",
                    "suggested_next_action": "Check the bridge addon handshake serialization.",
                }
            ],
        )

    validation_errors = validate_handshake(handshake)
    if validation_errors:
        return envelope(
            status="failed",
            host=host,
            port=port,
            connected=True,
            handshake=handshake,
            errors=validation_errors,
        )

    return envelope(status="success", host=host, port=port, connected=True, handshake=handshake)


def call_bridge_method(host: str, port: int, method: str, params: dict | None, timeout_ms: int) -> tuple[dict | None, dict | None]:
    if host not in LOCALHOSTS:
        return None, {
            "category": "process_error",
            "message": "Bridge connections are restricted to localhost by default.",
            "suggested_next_action": "Use 127.0.0.1 unless remote bridge access has been explicitly enabled.",
        }

    try:
        with socket.create_connection((host, port), timeout=max(timeout_ms / 1000, 0.001)) as connection:
            connection.settimeout(max(timeout_ms / 1000, 0.001))
            handshake = json.loads(read_line(connection))
            validation_errors = validate_handshake(handshake)
            if validation_errors:
                return None, validation_errors[0]
            request = {"id": uuid4().hex, "method": method, "params": params or {}}
            connection.sendall(json.dumps(request).encode("utf8") + b"\n")
            return json.loads(read_line(connection)), None
    except (OSError, json.JSONDecodeError) as exc:
        return None, {
            "category": "process_error",
            "message": str(exc),
            "suggested_next_action": "Start the Godot project with the runtime bridge enabled and retry.",
        }


def validate_handshake(handshake: dict[str, Any]) -> list[dict]:
    errors = []
    for key, expected_type in REQUIRED_HANDSHAKE.items():
        value = handshake.get(key)
        if not isinstance(value, expected_type) or value == "":
            errors.append(
                {
                    "category": "parse_error",
                    "message": f"Bridge handshake field `{key}` is required.",
                    "suggested_next_action": "Update the bridge addon to emit the documented hello handshake.",
                }
            )
    if handshake.get("type") != "hello":
        errors.append(
            {
                "category": "parse_error",
                "message": "Bridge handshake type must be `hello`.",
                "suggested_next_action": "Check the bridge protocol version and handshake payload.",
            }
        )
    return errors


def read_line(connection: socket.socket) -> str:
    chunks = []
    while True:
        chunk = connection.recv(1)
        if not chunk or chunk == b"\n":
            break
        chunks.append(chunk)
    return b"".join(chunks).decode("utf8")


def envelope(
    *,
    status: str,
    host: str,
    port: int,
    connected: bool,
    handshake: dict | None = None,
    errors: list[dict] | None = None,
) -> dict:
    return {
        "status": status,
        "command": "bridge-ping",
        "duration_ms": 0,
        "data": {
            "bridge": {
                "connected": connected,
                "host": "127.0.0.1" if host == "localhost" else host,
                "port": port,
                "protocol_version": handshake.get("protocol_version") if handshake else None,
                "handshake": handshake,
            }
        },
        "errors": errors or [],
        "warnings": [],
        "evidence": {"localhost_only": True},
    }
