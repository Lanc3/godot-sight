# Cursor Setup

Use the template files in `templates/` when adding Sight Creative to a Cursor
workspace.

## MCP servers

Copy `templates/.cursor/mcp.json` into the target project's `.cursor/mcp.json`,
then replace `/absolute/path/to/godot-sight` with this checkout.

The template registers:

- `godot-sight`, the runtime evidence server
- `sight-creative`, the creative workflow server

## Skills

Copy the relevant skills into the target project's `.cursor/skills/` directory:

- `skills/game-creative-loop`
- `skills/mda-evidence-review`
- `skills/reframe-design`
- `skills/game-ui-friction-audit`
- `skills/playwrite-creative-loop`

Use the creative loop for mechanics, movement, combat, UI, onboarding, levels,
economy, progression, game feel, and player-experience work.
