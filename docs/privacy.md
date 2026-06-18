# Privacy

Sight Creative and Godot Sight are local-first.

## Captured data

The system may store:

```text
runtime logs
scene trees
viewport screenshots
playtest results
Playwrite input traces
telemetry events and metrics
creative session artifacts
local file paths
```

## Default behavior

- No cloud upload by default.
- Evidence is written under the local project.
- Exports require an explicit command.
- Playwrite capture stays inside the Godot game.

## Redaction

Future export tools should support redaction for:

- local usernames in file paths
- text input events
- screenshot regions
- telemetry payload fields
- private precedent references

## User responsibilities

Developers should avoid putting secrets in telemetry payloads, logs, scene node names, or UI labels.
