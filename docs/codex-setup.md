# Codex Setup

Use the template files in `templates/` when adding Sight Creative to a Godot
project or local Codex workspace.

## MCP servers

Copy `templates/.codex/config.toml` into the Codex configuration location used
by your client, then replace `/absolute/path/to/godot-sight` with this checkout.

The template registers:

- `godot-sight`, the runtime evidence server
- `sight-creative`, the creative workflow server

## Project instructions

Copy `templates/AGENTS.md` into the target project. It tells Codex to use the
creative loop for mechanics, movement, combat, UI, onboarding, levels, economy,
progression, game feel, and player-experience work.

## Expected agent behavior

For creative work, Codex should follow:

```text
brief -> concepts -> experiment -> implementation -> evidence -> decision
```

It should not jump straight to implementation unless the task is a narrow bug
fix with no design implication.
