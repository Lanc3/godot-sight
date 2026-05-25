# godot-sight-supervisor

Python CLI and process supervisor for Godot Sight.

The supervisor provides the `godot-sight` command used by the MCP server and by
direct CLI workflows. It can:

- diagnose local prerequisites with `doctor`
- inspect Godot project metadata with `project-info`
- verify GDScript parse/runtime startup errors with `verify`
- launch and stop managed Godot scenes with `run` and `stop`
- inspect runtime state with `runtime-state`
- read logs with `logs`
- talk to the Godot bridge for scene trees, screenshots, input actions, and
  deterministic playtests
- read the latest generated report with `report latest`

## Install

From the repository root:

```bash
python -m pip install -e packages/supervisor
godot-sight doctor --json
```

## Test

```bash
python -m pytest packages/supervisor/tests
```

For the full project overview, see the repository root `README.md`.
