# Runtime State Contract

Runtime state combines structured evidence from the running Godot process.

## Runtime State Shape

```json
{
  "process": {
    "running": true,
    "pid": 1234,
    "started_at": "iso timestamp"
  },
  "godot": {
    "version": "string",
    "project_path": "string",
    "current_scene": "res://main.tscn"
  },
  "bridge": {
    "connected": true,
    "protocol_version": "1",
    "latency_ms": 3
  },
  "logs": {
    "recent": []
  },
  "scene_tree": {},
  "ui": {},
  "last_screenshot": "optional path"
}
```

## Use

Agents should call runtime state after:

- launching a scene
- failed verification
- failed playtest
- input simulation
- unexpected timeout
