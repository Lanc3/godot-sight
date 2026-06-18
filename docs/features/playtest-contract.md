# Playtest Contract

Playtests are deterministic YAML files that describe user actions and assertions.

## Example

```yaml
name: smoke_main_menu
scene: res://main.tscn
timeout_ms: 10000
steps:
  - wait_ms: 500
  - assert_node_exists:
      path: /root/Main
  - screenshot:
      name: main_menu_loaded
  - input_action:
      action: ui_accept
      duration_ms: 100
  - wait_ms: 200
```

## Supported Steps (Shipped in v0.9.0)

All 12 step kinds in the contract are implemented and tested. Each is exercised
by at least one passing test in `packages/supervisor/tests/test_playtest.py`.

```yaml
- wait_ms: 500
- input_action:
    action: move_right
    duration_ms: 250
- mouse_click:
    x: 100
    y: 200
    button: left          # optional; one of left | right | middle (default: left)
- assert_node_exists:
    path: /root/Main/Player
- assert_node_visible:
    path: /root/Main/HUD
- assert_text_contains:
    path: /root/Main/HUD/Label
    text: Start
- assert_position_changed:
    path: /root/Main/Player
    within_ms: 1000       # max wait time before failing
    min_delta: 1.0        # optional; minimum euclidean distance (default: 1.0)
    global: false         # optional; use global_position if true (default: false)
- assert_event_count:
    event: dash_started
    min: 1
- assert_event_sequence:
    events: [dash_started, momentum_debt_added, debt_repayment_started]
- assert_metric_range:
    metric: dash_debt
    min: 10
    max: 50
- assert_state_entered:
    state: combat_phase
    value: repayment_window
- screenshot:
    name: after_action
```

Step semantics:

| Step | Behavior | Bridge method | Failure mode |
|------|----------|---------------|--------------|
| `wait_ms: <int>` | Sleep N ms, capped only by the playtest timeout. | none (pure Python) | never fails |
| `input_action: { action, duration_ms }` | Trigger an `InputMap` action. | `input.action` | bridge unreachable or action not in InputMap |
| `mouse_click: { x, y, button? }` | Synthesise a mouse button press + release at viewport coordinates `(x, y)`. | `input.mouse_click` | bridge error, invalid coords, unknown button |
| `assert_node_exists: { path }` | Look up the live scene tree and verify a node at exact path. | `scene_tree.get` | path not found in tree |
| `assert_node_visible: { path }` | Verify the node at `path` has `visible == true` AND `is_visible_in_tree() == true`. | `scene_tree.get` | path not found, node is not a `CanvasItem`, or node not visible-in-tree |
| `assert_text_contains: { path, text }` | Verify the node's `text` property contains the substring `text`. | `scene_tree.get` | path not found, node has no `text` property, or substring not found |
| `assert_position_changed: { path, within_ms, min_delta?, global? }` | Compare against the node's first-seen `position` (or `global_position` if `global: true`) from earlier scene-tree assertions, then poll the scene tree every ~100 ms until the euclidean delta meets `min_delta` (default 1.0). If no earlier baseline exists, snapshot at the start of this step and use the same polling behavior. | `scene_tree.get` (multiple) | path not found, node has no position, or `within_ms` elapsed without sufficient movement |
| `assert_event_count: { event, min?, max?, exact? }` | Count telemetry events by name and verify the count. | `telemetry.get` | bridge error, malformed trace, or count outside requested bounds |
| `assert_event_sequence: { events }` | Verify telemetry event names occurred in order, allowing other events between them. | `telemetry.get` | bridge error, malformed trace, or missing ordered sequence |
| `assert_metric_range: { metric, min?, max? }` | Verify at least one numeric telemetry metric sample falls inside the requested range. | `telemetry.get` | bridge error, malformed trace, no numeric sample, or no sample in range |
| `assert_state_entered: { state, value? }` | Verify telemetry state transition entered the named state, optionally with a specific value. | `telemetry.get` | bridge error, malformed trace, or state/value not observed |
| `screenshot: { name? }` | Capture viewport PNG and write `<run>/screenshots/<NNN>_<sanitised_name>.png`. Path appended to `result.screenshots` and listed in the markdown report. | `screenshot.capture` | bridge error, missing image data, or invalid base64 |

### Scene tree serialisation

Implementing the new assertions required extending `_serialize_node` on the
bridge side. Each node now emits these additional optional fields when they
apply (i.e. the node class supports them):

| Field | Emitted when | Type |
|-------|--------------|------|
| `visible` | node `is CanvasItem` | bool |
| `visible_in_tree` | node `is CanvasItem` | bool |
| `position` | node `is Node2D` or `is Control` | `{x: float, y: float}` |
| `global_position` | node `is Node2D` or `is Control` | `{x: float, y: float}` |
| `text` | node has a String-typed `text` property (Label, Button, LineEdit, TextEdit, RichTextLabel, BaseButton subclasses) | string |

Plain `Node` instances and non-visual nodes (Timer, AudioStreamPlayer, etc.)
do not emit these fields, keeping the JSON payload compact for deep scene
trees.

## Result Shape

```json
{
  "status": "success | failed | timeout",
  "playtest": "smoke_main_menu",
  "scene": "res://main.tscn",
  "steps_run": 5,
  "failed_step": null,
  "assertions": [
    { "kind": "assert_node_exists", "ok": true, "path": "/root/Main", "message": "Node exists: /root/Main" }
  ],
  "screenshots": [
    "/abs/path/.godot_sight/runs/<id>/screenshots/001_opening.png"
  ],
  "logs": [],
  "report_path": "/abs/path/.godot_sight/runs/<id>/report.md"
}
```

### Screenshot file naming

Files are named `<NNN>_<sanitized_name>.png` where:

- `<NNN>` is the zero-padded step index (sortable, collision-free across steps).
- `<sanitized_name>` is the YAML `name:` field with non-alphanumeric characters
  (except `-` and `_`) stripped. If empty or missing, falls back to `step_<index>`.

Example: `- screenshot: { name: "Main Menu Loaded!" }` at step index 2 produces
`002_MainMenuLoaded.png`.

## Run-dir layout

Each playtest writes the same three companion files as a `verify` run so that
`godot_sight_latest_report` returns non-null paths for all of them:

```
<project>/.godot_sight/runs/<run-id>/
├── report.md            Human-readable summary (status, scene, failure, evidence)
├── result.json          Full result envelope: {"playtest_result": {...}, "errors": [...]}
├── logs.txt             Tail of the managed Godot process's logs (looked up via
│                        runtime.json) plus a header. Header-only if no managed
│                        process is recorded (e.g. when the user launched Godot
│                        manually before running the playtest).
└── screenshots/         PNGs from `screenshot:` steps (only if any were taken).
    ├── 000_opening.png
    └── 001_after_action.png
```

`result.json` is structured for downstream tooling: the `playtest_result` key
contains the same envelope that `godot-sight playtest --json` returns under
`data.playtest_result`, and `errors` is a flat list of structured error dicts.

`logs.txt` is **not** a per-playtest process log (playtests do not start their
own Godot process). It is a snapshot of the managed game's `logs.txt`
(referenced from `.godot_sight/runtime.json`) at playtest end, capped at the
last 200 lines. If no managed process is recorded, the file contains a header
explaining that and pointing the user at the IDE / console.
