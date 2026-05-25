# Godot Sight Playtests

Playtests are deterministic YAML files describing a sequence of waits, inputs, and assertions against a running Godot scene. The supervisor parses them, drives the bridge, and writes a markdown report.

## File Layout

Put playtests under `playtests/` at the project root. Run with:

```json
{
  "server": "godot-sight",
  "toolName": "godot_sight_run_playtest",
  "arguments": {
    "project": "<absolute-path-to-your-godot-project>",
    "file": "<absolute-path-to-your-project>/playtests/mcp_smoke.yml",
    "port": 8765,
    "timeout_ms": 30000
  }
}
```

> **Path-escaping note:** when invoking MCP tools whose arguments are JSON,
> Windows paths need double-escaped backslashes (`C:\\dev\\my-game`). Unix paths
> need no escaping.

**The game must already be running** — `run_playtest` does not auto-launch. Standard flow:

```
godot_sight_run_scene  →  wait 6 s  →  godot_sight_run_playtest  →  godot_sight_stop
```

---

## Top-Level Schema

```yaml
name: <string>           # required — unique slug, used in the report
scene: <res://path>      # required — informational only (does NOT auto-launch)
timeout_ms: <int>        # required — total budget across all steps
steps:                   # required — ordered list, see below
  - <step>
  - <step>
```

The supervisor will fail with `parse_error` if any of these fields is missing or `steps` is not a list.

---

## Shipped Step Kinds (v0.9.0)

All 8 contract step kinds are implemented and have automated test coverage in `packages/supervisor/tests/test_playtest.py`:

### `wait_ms`

```yaml
- wait_ms: 500
```

Sleep N milliseconds. **Capped at 10 ms per step internally** (the supervisor uses `min(N/1000, 0.01)` so it can't block CI for long). For long real waits during local debugging, chain multiple `wait_ms` steps.

### `input_action`

```yaml
- input_action:
    action: ui_accept
    duration_ms: 100
```

Sends a Godot `InputMap` action through the bridge. `action` must be defined in `project.godot`'s `[input]` section. `duration_ms` is logged but does not currently hold the key down — the bridge presses + releases in the same frame.

### `assert_node_exists`

```yaml
- assert_node_exists:
    path: /root/MainMenu/MenuPanel/CenterContainer/StartButton
```

Pulls the live scene tree and checks whether any node has that exact `path`. Paths are case-sensitive. **Use `get_scene_tree` first to copy the exact path** — children of `Control`/`Container` nodes are easy to misname.

### `screenshot`

```yaml
- screenshot:
    name: main_menu_loaded
```

Captures a PNG from the running viewport through the bridge and saves it to
`<.godot_sight/runs/<run-id>/screenshots/<NNN>_<name>.png>`, where `NNN` is the
zero-padded step index and `<name>` is sanitized (only `[A-Za-z0-9_-]` survive;
fallback is `step_<index>` if `name` is omitted or empty). The full path is
appended to `result.screenshots` and listed in the markdown report's
`## Evidence` section.

If the bridge returns an error or the base64 payload is malformed, the step
fails loudly with `assertion: screenshot` and the playtest stops — no silent
success.

You can chain multiple screenshots in a single playtest; their index-prefixed
filenames sort in step order:

```yaml
steps:
  - wait_ms: 10
  - screenshot: { name: opening }       # → screenshots/001_opening.png
  - input_action: { action: ui_accept }
  - wait_ms: 300
  - screenshot: { name: after_accept }  # → screenshots/004_after_accept.png
```

### `mouse_click`

```yaml
- mouse_click:
    x: 100
    y: 200
    button: left        # optional: left | right | middle (default: left)
```

Synthesises a mouse button press + release at viewport coordinates `(x, y)` through the bridge (`input.mouse_click`). Coordinates are in viewport space (top-left is `(0, 0)`). Failure modes: bridge error, non-numeric coords, or unknown button name.

### `assert_node_visible`

```yaml
- assert_node_visible:
    path: /root/Main/HUD
```

Pulls the scene tree, locates the node, and asserts both `visible == true` AND `is_visible_in_tree() == true`. Fails if the path is missing, the node isn't a `CanvasItem` subclass (so visibility is undefined), or the node is hidden anywhere up the visibility chain.

### `assert_text_contains`

```yaml
- assert_text_contains:
    path: /root/Main/HUD/Label
    text: Start
```

Pulls the scene tree and checks whether `node.text` contains the given substring (`in` semantics, case-sensitive). Works on any node with a String-typed `text` property: `Label`, `Button` and subclasses, `LineEdit`, `TextEdit`, `RichTextLabel`. Fails on missing path, no `text` property, or substring absent.

### `assert_position_changed`

```yaml
- assert_position_changed:
    path: /root/Main/Player
    within_ms: 1000      # max wait time
    min_delta: 1.0       # optional, default 1.0 (euclidean distance)
    global: false        # optional, default false; use global_position if true
```

Takes an initial position snapshot, then polls the scene tree every ~100 ms until either the euclidean distance from the initial position meets `min_delta`, OR `within_ms` elapses. Stateful (uses prior snapshots). Set `global: true` to compare `global_position` instead of local `position`. Fails on missing path, no position property, or timeout without sufficient movement.

---

## Failure Categories Across Step Kinds

All shipped step kinds fail loudly with a specific `failed_step.assertion` value. None silently succeed when work didn't happen:

| Step | Failure modes |
|------|--------------|
| `wait_ms` | never fails |
| `input_action` | bridge unreachable, action not in `InputMap`, bridge returned error status |
| `mouse_click` | bridge unreachable, non-numeric `x`/`y`, invalid `button` name |
| `assert_node_exists` | path missing in tree |
| `assert_node_visible` | path missing, node isn't `CanvasItem`, not visible-in-tree |
| `assert_text_contains` | path missing, node has no `text` property, substring absent |
| `assert_position_changed` | path missing, node has no position, no movement within `within_ms` |
| `screenshot` | bridge returned failed status, missing image data, invalid base64 |

---

## Outcome and Report

`run_playtest` returns:

```json
{
  "status": "success | failed | timeout",
  "playtest": "<name from YAML>",
  "scene": "<scene from YAML>",
  "steps_run": <int>,
  "failed_step": null | {"index": int, "assertion": "<kind>", "message": "..."},
  "assertions": [{ "kind": "...", "ok": bool, "message": "..." }],
  "screenshots": [],
  "logs": [],
  "report_path": "<.godot_sight/runs/<run_id>/report.md>"
}
```

The markdown report has fixed sections: Status / Command / Run ID / Project / Scene, Summary, Failure, Evidence, Likely Causes, Suggested Next Actions, Raw Paths. Read it back when a playtest fails — it's the canonical evidence for the agent.

---

## Recipes

### Minimal smoke (matches `playtests/mcp_smoke.yml`)

```yaml
name: mcp_smoke
scene: res://scenes/main/MainMenu.tscn
timeout_ms: 15000
steps:
  - wait_ms: 500
  - assert_node_exists:
      path: /root/MainMenu
```

### Verify menu buttons mounted

```yaml
name: main_menu_buttons
scene: res://scenes/main/MainMenu.tscn
timeout_ms: 15000
steps:
  - wait_ms: 500
  - assert_node_exists:
      path: /root/MainMenu/MenuPanel/CenterContainer/StartButton
  - assert_node_exists:
      path: /root/MainMenu/MenuPanel/CenterContainer/ContinueButton
  - assert_node_exists:
      path: /root/MainMenu/MenuPanel/CenterContainer/ExitButton
```

### Drive an input and re-check tree

```yaml
name: open_options_dialog
scene: res://scenes/main/MainMenu.tscn
timeout_ms: 20000
steps:
  - wait_ms: 500
  - assert_node_exists:
      path: /root/MainMenu
  - input_action:
      action: ui_accept
      duration_ms: 100
  - wait_ms: 300
  - assert_node_exists:
      path: /root/MainMenu/OptionsDialog
```

### Negative test (used in upstream regression suite)

```yaml
name: failing_inventory
scene: res://main.tscn
timeout_ms: 10000
steps:
  - wait_ms: 10
  - assert_node_exists:
      path: /root/Main/Inventory   # known absent — expected to FAIL
```

Useful for confirming the supervisor's failure-reporting path still works after changes.

---

## Authoring Workflow

1. **Run the scene under MCP** (`run_scene`).
2. **Wait 6 s, then `get_scene_tree`** to copy exact node paths.
3. **Write the YAML** in `playtests/`.
4. **Stop the scene** (`stop`), or keep it alive if iterating quickly.
5. **Run `run_playtest`** — if it fails, read `data.data.playtest_result.failed_step.message` first.
6. **Inspect the report** at `data.evidence.report_file` for the human-readable summary.

If a path that looks correct keeps failing `assert_node_exists`, the cause is almost always:
- Wrong casing in a node name.
- The node mounts later than your `wait_ms` budget — increase the wait.
- A scene change replaced the tree — re-run `get_scene_tree`.
