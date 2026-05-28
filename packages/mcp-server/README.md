# @godot-sight/mcp-server

MCP server for Godot Sight. It exposes the Python `godot-sight` supervisor as
16 Model Context Protocol tools:

- `godot_sight_doctor`
- `godot_sight_project_info`
- `godot_sight_verify_project`
- `godot_sight_run_scene`
- `godot_sight_stop`
- `godot_sight_get_logs`
- `godot_sight_get_runtime_state`
- `godot_sight_get_scene_tree`
- `godot_sight_screenshot`
- `godot_sight_input_action`
- `godot_sight_run_playtest`
- `godot_sight_playwrite_capture_start`
- `godot_sight_playwrite_capture_stop`
- `godot_sight_playwrite_replay`
- `godot_sight_playwrite_promote`
- `godot_sight_latest_report`

## Playwrite Tools

The Playwrite tools are thin wrappers around supervisor commands:

- `godot_sight_playwrite_capture_start` starts a focused Godot-runtime capture session.
- `godot_sight_playwrite_capture_stop` stops capture and writes a Draft Playwrite.
- `godot_sight_playwrite_replay` replays a `.playwrite.yml` through the bridge and returns replay evidence paths.
- `godot_sight_playwrite_promote` turns a successful replay `result.json` plus selected Evidence Checkpoints into a Wrapper Playtest.

Promotion keeps raw Playwrites separate from assertion-rich Playtests: the generated wrapper playtest references the `.playwrite.yml` instead of inlining the event trace.

## Requirements

- Node.js 22+
- Python supervisor installed on PATH as `godot-sight`

From the repository root:

```bash
npm install
python -m pip install -e packages/supervisor
npm test --workspace packages/mcp-server
```

## Run

```bash
npx godot-sight-mcp
```

Most users should configure this through their MCP client using one of the
examples in `packages/examples/mcp/`.
