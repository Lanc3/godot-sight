# CLI Contract

The CLI is the stable local interface used by humans, MCP, and tests.

## Binary Name

```bash
godot-sight
```

## Global Rules

All commands must support:

```bash
--json
--project <path>
--timeout-ms <ms>
```

Where relevant.

## Output Envelope

Every JSON response must use:

```json
{
  "status": "success | failed | timeout | not_available | misconfigured | unsupported",
  "command": "string",
  "duration_ms": 0,
  "data": {},
  "errors": [],
  "warnings": [],
  "evidence": {}
}
```

## Error Object

```json
{
  "category": "parse_error | runtime_error | missing_dependency | process_error | assertion_failure | timeout | unknown",
  "message": "string",
  "file": "optional string",
  "line": "optional number",
  "column": "optional number",
  "scene": "optional string",
  "node_path": "optional string",
  "suggested_next_action": "optional string"
}
```

## Required Commands

See root `PLAN.md`.
