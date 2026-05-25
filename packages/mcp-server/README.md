# @godot-sight/mcp-server

MCP server for Godot Sight. It exposes the Python `godot-sight` supervisor as
12 Model Context Protocol tools:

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
- `godot_sight_latest_report`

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
