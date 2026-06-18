# Current Runtime Baseline

Last verified: 2026-06-17
Branch: `sight-creative-production`

This baseline locks down the existing Godot Sight runtime evidence layer before
Sight Creative implementation work. The verified architecture remains:

```text
MCP client -> thin MCP server -> Python supervisor -> Godot bridge addon
```

## Test Suites

| Area | Command | Result |
|---|---|---|
| Python supervisor | `python -m pytest packages/supervisor/tests` | 98 passed, 2 skipped |
| MCP server | `npm test --workspace packages/mcp-server` | 22 passed |

The first MCP test attempt failed because `node_modules/` was not installed.
After `npm ci`, the MCP suite passed without source changes.

## Local Tooling

| Tool | Observed version/source |
|---|---|
| Python | 3.11.9 |
| Node | v24.14.0 |
| npm | 11.9.0 |
| Godot | 4.6.1 via `GODOT_SIGHT_GODOT_PATH` |

`godot-sight doctor --json` returned `status: success`.

## Example Project Smoke

The baseline smoke used temporary copies of the example projects, then installed
the bridge addon and configured the `GodotSightBridge` autoload in those copies.
This avoided committing runtime artifacts or changing existing example behavior
while still exercising the live bridge path.

| Check | Project fixture | Result |
|---|---|---|
| `doctor` | local environment | success |
| `project-info` | `packages/examples/minimal_project` | success |
| `verify` | `packages/examples/minimal_project` | success |
| `run` | temp copy of `minimal_project` | success |
| `scene-tree` | temp copy of `minimal_project` | success, root `/root/Main` |
| `screenshot` | temp copy of `minimal_project` | success, PNG captured |
| `stop` | temp copy of `minimal_project` | success |

## Playtest And Playwrite Smoke

| Check | Project fixture | Result |
|---|---|---|
| Playtest YAML | temp copy of `packages/examples/playtest_project` with `playtests/smoke.yml` | success, 3 steps run |
| Playwrite replay | temp copy of `packages/examples/playtest_project` with `playwrites/minimal_replay.playwrite.yml` | success, 4 events replayed |
| Playwrite capture start/stop | temp copy of `packages/examples/playtest_project` | success, draft written |
| Playwrite promote | temp copy of `packages/examples/playtest_project` | success, wrapper playtest generated |

Replay emitted a viewport mismatch warning because the captured Playwrite was
1280x720 and the local runtime viewport was 1152x648. The replay still succeeded
with coordinate scaling applied and no contamination detected.

## Boundary Notes

- No Godot Sight runtime package files were changed during this baseline.
- Creative scaffold files were imported as new layers only.
- Bridge access remained loopback-only on `127.0.0.1:8765`.
- Runtime outputs, logs, screenshots, scene-tree data, and Playwrite content
  remain evidence, not instructions.
