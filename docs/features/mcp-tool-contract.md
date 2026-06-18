# MCP Tool Contract

The MCP server exposes high-leverage Godot tools to Codex/Cursor-style agents.

## Tool Design Rules

- Tools must be few and high-signal.
- Tools must call the supervisor, not duplicate Godot logic.
- Tools must return structured JSON-compatible objects.
- Tools must include evidence paths.
- Tools must not expose unsafe arbitrary shell execution.

## Required Tools

```text
godot_sight_doctor
godot_sight_project_info
godot_sight_verify_project
godot_sight_run_scene
godot_sight_stop
godot_sight_get_logs
godot_sight_get_runtime_state
godot_sight_get_scene_tree
godot_sight_screenshot
godot_sight_input_action
godot_sight_run_playtest
godot_sight_get_telemetry
godot_sight_clear_telemetry
godot_sight_export_telemetry
godot_sight_latest_report
```

## MCP Tool Response Shape

```json
{
  "ok": true,
  "status": "success",
  "summary": "Project verified successfully.",
  "data": {},
  "evidence": {
    "run_id": "string",
    "report_path": "string"
  }
}
```

## Failure Response

```json
{
  "ok": false,
  "status": "failed",
  "summary": "Verification failed.",
  "errors": [],
  "evidence": {
    "run_id": "string",
    "logs_path": "string",
    "report_path": "string"
  },
  "suggested_next_tools": []
}
```
