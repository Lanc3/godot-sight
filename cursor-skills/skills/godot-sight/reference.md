# Godot Sight MCP — Tool Reference

Full argument list and response shape for every MCP tool exposed by the Godot Sight MCP server (configured as `godot-sight` under `mcpServers:` in your MCP client config; some clients prepend a slug like `project-<n>-godot-sight`). All arguments are JSON-typed; `project`/`file` are absolute paths (escape backslashes on Windows: `C:\\dev\\my-game`).

Common optional args (omitted from each tool below unless required):

| Arg | Type | Default | Meaning |
|-----|------|---------|---------|
| `host` | string | `127.0.0.1` | Bridge host. Bridge tools refuse anything not in `{127.0.0.1, localhost, ::1}`. |
| `port` | int | `8765` | Bridge port. |
| `timeout_ms` | int | varies | Overall timeout for the tool call. |

Common response fields (every tool):

| Field | Meaning |
|-------|---------|
| `ok` | `true` when `status == "success"`. |
| `status` | `success` / `failed` / `timeout` / `not_available` / `misconfigured` / `unsupported`. |
| `summary` | Short human string. |
| `data` | Tool-specific payload (mirrors the underlying supervisor JSON). |
| `errors[]` | Each has `category`, `message`, often `suggested_next_action`. |
| `evidence` | Paths to artifacts (run dir, report, logs, screenshots). |
| `suggested_next_tools[]` | MCP names the server thinks you should try next. |

---

## Static tools (no game running)

### `godot_sight_doctor`

Diagnose env: Godot path, Python, Node, OS.

| Arg | Required | Notes |
|-----|----------|-------|
| `timeout_ms` | no | Default 5000 ms. |

**Do NOT pass `project`.** The supervisor's `doctor` subcommand doesn't accept it.

Useful response fields:
- `data.data.godot.path` — resolved Godot executable.
- `data.data.godot.version` — engine version string.
- `data.evidence.godot_path_source` — `GODOT_SIGHT_GODOT_PATH` or `PATH`.

Status `not_available` → set `GODOT_SIGHT_GODOT_PATH` in `.cursor/mcp.json`.

---

### `godot_sight_project_info`

Read `project.godot` metadata without launching anything.

| Arg | Required |
|-----|----------|
| `project` | **yes** |

Useful response fields:
- `data.data.project.name`
- `data.data.project.main_scene`
- `data.data.project.config_version`

---

### `godot_sight_verify_project`

Headless Godot pass over the project. Loads every script and scene; surfaces parse errors and missing resources.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `timeout_ms` | no (default 5000 ms; bump to 60–120 s for large projects) |

Useful response fields:
- `data.data.summary.script_count`
- `data.evidence.report_file` — markdown report.
- `data.evidence.logs_file` — full Godot stderr.

A successful verify is the cheapest way to confirm the project loads at all. Use before `run_scene` on a fresh checkout or after big refactors.

---

### `godot_sight_get_logs`

Read the most recent run's stdout/stderr.

| Arg | Required |
|-----|----------|
| `project` | **yes** |

(The MCP tool wraps `godot-sight logs`, which always tails 200 lines.)

Useful response fields:
- `data.data.recent[]` — array of recent lines.
- `data.evidence.logs_file` — full file path.
- `data.evidence.report_file` — markdown report.

Reads from the latest `<project>/.godot_sight/runs/<run_id>/logs.txt`. Works after the game has stopped — useful for post-mortem.

---

### `godot_sight_get_runtime_state`

Inspect the currently-managed Godot process. The supervisor command is `runtime-state`.

| Arg | Required |
|-----|----------|
| `project` | **yes** |

Useful response fields:
- `data.status` — `success` (process known), `not_available` (no managed process), or `failed` (corrupt state file).
- `data.data.process.running` — `true` only if the recorded PID is currently alive.
- `data.data.process.pid` — the OS PID of the managed game.
- `data.data.process.run_id` — the run dir name (matches `<project>/.godot_sight/runs/<run_id>/`).
- `data.data.process.started_at` — ISO timestamp the game was launched.
- `data.data.process.scene` — scene path passed to `run_scene`.
- `data.data.logs.path` — `logs.txt` for the running process.
- `data.warnings[]` — populated when the recorded PID is no longer alive (stale state); run `stop` to clear it.

This **is** a live ping — it cross-platform-checks the PID (`os.kill(pid, 0)` on POSIX, `tasklist /FI` on Windows) and tells you whether the game is actually still running. For scene-graph inspection use `get_scene_tree`; for the latest run's evidence files use `latest_report`.

---

### `godot_sight_latest_report`

Read the most recent run's artifacts (verify or playtest). The supervisor command is `report latest`.

| Arg | Required |
|-----|----------|
| `project` | **yes** |

Useful response fields:
- `data.data.report.run_id`
- `data.data.report.markdown_path` — `report.md` (always present).
- `data.data.report.result_json_path` — `result.json` (verify + playtest write this; non-null since v0.9.0 for both).
- `data.data.report.logs_path` — `logs.txt` (verify writes the process logs; playtest writes a tail of the managed game's logs).
- `data.data.report.screenshots[]` — paths to screenshots captured this run.
- `data.data.report.suggested_next_action` — first error's fix hint if the run failed.

---

## Process control

### `godot_sight_run_scene`

Launches the project at a chosen scene under supervision.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `scene` | **yes** — `res://...` path |
| `timeout_ms` | no (default 5000 ms — affects only the *startup* probe; the game keeps running) |

Useful response fields:
- `data.data.process.pid`
- `data.data.process.run_id`
- `data.data.process.running` — should be `true`.
- `data.evidence.runtime_state_file` — `<project>/.godot_sight/runtime.json` tracks the live PID.

**Returns as soon as the PID is alive — not when the scene is ready.** Wait 5–8 s before calling bridge tools.

Only one managed process per project at a time. Call `stop` before launching again, or the new run will overwrite `runtime.json` and orphan the old PID.

---

### `godot_sight_stop`

Terminates the managed Godot process (Windows: `taskkill /T /F`).

| Arg | Required |
|-----|----------|
| `project` | **yes** |

If no managed process exists, returns `success` with a warning — safe to call defensively. **Always call after a `run_scene`** — leaving the game alive holds port 8765.

---

## Bridge tools (require running game + bridge on `:8765`)

All bridge tools follow the same failure pattern:
- `not_available` + `process_error` "connection refused" → game not running.
- `not_available` + `process_error` "timed out" → bridge bound but not polling (check `@tool` on autoload).
- `failed` + `parse_error` on `handshake` → bridge running but addon out of sync; reinstall.

### `godot_sight_get_scene_tree`

Serialise the current scene tree from the live game.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `port` | no (default 8765) |
| `timeout_ms` | no (default 5000 ms; recommend 10–15 s) |

Useful response fields:
- `data.data.scene_tree.root` — recursive `{name, type, path, children[]}`.

Use this to:
- Confirm the bridge is alive before other bridge tools.
- Find the exact `path` for `assert_node_exists` in a playtest.
- Verify a UI element actually mounted after a scene change.

---

### `godot_sight_screenshot`

Capture the live viewport as PNG.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `port` | no |
| `timeout_ms` | no (default 5000 ms; bump for high-res or busy frames) |

Useful response fields:
- `data.data.screenshot.path` — saved PNG, absolute path under `.godot_sight/runs/<run_id>/screenshots/`.
- `data.data.screenshot.width`, `height`, `mime_type`.

The bridge sends a base64 PNG; the supervisor decodes it to disk. Black screenshots usually mean you captured before the first render — add a `wait_ms` if scripting.

---

### `godot_sight_input_action`

Press and release a Godot `InputMap` action.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `action` | **yes** — must exist in `project.godot` `[input]` section |
| `duration_ms` | **yes** — positive integer (currently the bridge presses + releases in the same frame; the value is logged in the trace but does not hold the key) |
| `port` | no |
| `timeout_ms` | no |

Useful response fields:
- `data.data.input.accepted` — `false` means the action name isn't in `InputMap`.
- `data.evidence.trace_file` — JSON trace.

**Only `InputMap` actions work.** No raw key codes, no coordinate clicks. If you need a mouse click, define a custom action in the project and bind it to the desired event.

---

### `godot_sight_run_playtest`

Execute a YAML playtest against the running game.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `file` | **yes** — absolute path to `.yml` |
| `port` | no |
| `timeout_ms` | no (default 10000 ms; sum of all `wait_ms` + bridge round trips) |

Useful response fields:
- `data.data.playtest_result.status` — `success` / `failed` / `timeout`.
- `data.data.playtest_result.steps_run`
- `data.data.playtest_result.assertions[]` — every assertion's `ok` + `message`.
- `data.data.playtest_result.failed_step` — `null` on success.
- `data.evidence.report_file` — markdown report.

**The playtest YAML's `scene:` field is informational.** It does not auto-launch the scene. Call `run_scene` first with that path.

See [playtests.md](playtests.md) for the YAML grammar.

---

## Playwrite tools

These tools support the Player Writer flow. Capture and replay produce raw Playwrites; promotion turns a successful replay plus Evidence Checkpoints into a Wrapper Playtest.

### `godot_sight_playwrite_capture_start`

Start Playwrite Capture in the running Godot game.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `name` | **yes** |
| `scene` | no — optional Start Scene metadata |
| `port` | no |
| `timeout_ms` | no |

### `godot_sight_playwrite_capture_stop`

Stop capture and write a Draft Playwrite.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `name` | **yes** |
| `port` | no |
| `timeout_ms` | no |

Useful response fields:
- `data.data.playwrite_capture_result.draft_path`
- `data.data.playwrite_capture_result.events_captured`

### `godot_sight_playwrite_replay`

Replay a `.playwrite.yml` through the Godot bridge.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `file` | **yes** |
| `strict_compatibility` | no |
| `speed_multiplier` | no |
| `port` | no |
| `timeout_ms` | no |

Use a Replay Guard before calling this interactively: warn the user not to touch input devices until replay completes.

### `godot_sight_playwrite_promote`

Promote a successful replay `result.json` plus selected Evidence Checkpoints into a Wrapper Playtest.

| Arg | Required |
|-----|----------|
| `project` | **yes** |
| `file` | **yes** |
| `verified_run` | **yes** — replay `result.json` |
| `output` | no |
| `name` | no |
| `assert_node_exists[]` | no |
| `assert_node_visible[]` | no |
| `assert_text_contains[]` | no — `{path, text}` objects |
| `assert_position_changed[]` | no |
| `screenshots[]` | no |

Promotion requires at least one Evidence Checkpoint. The generated Wrapper Playtest references the raw Playwrite instead of inlining the event trace.

---

## Error category cheat sheet

The `errors[].category` field uses a closed vocabulary:

| Category | Means |
|----------|-------|
| `parse_error` | Bad JSON, bad YAML, bad handshake payload. |
| `runtime_error` | Engine raised an error during the call. |
| `missing_dependency` | Godot/Python/Node not found on the host. |
| `process_error` | TCP refused/timed out, taskkill failed, supervisor crash. |
| `assertion_failure` | A playtest assertion returned false. |
| `timeout` | Step or overall budget exceeded. |
| `unknown` | Catch-all — read `message`. |

Always read `errors[0].suggested_next_action` before retrying — it usually names the exact fix.
