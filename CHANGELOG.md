# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.9.0] — 2026-05-25

First public release candidate. All 12 MCP tools verified end-to-end against a
real Godot 4.6 project. Full system: runtime + Cursor skills + engine reference
library.

### Added — Runtime system

- **Python supervisor** (`packages/supervisor/`) with the `godot-sight` CLI exposing
  12 subcommands: `doctor`, `project-info`, `verify`, `run`, `stop`, `logs`,
  `runtime-state`, `scene-tree`, `screenshot`, `input`, `playtest`, `report latest`.
- **TypeScript MCP server** (`packages/mcp-server/`) wrapping the supervisor as 12
  MCP tools (one per subcommand), with strict argument schemas and stdio transport.
- **Godot bridge addon** (`packages/godot-addon/addons/godot_sight_bridge/`) — a
  localhost TCP bridge on port `8765` enabling live scene-tree inspection,
  screenshot capture, input injection, and deterministic playtest execution.
- **Six example Godot projects** under `packages/examples/` covering minimal,
  broken-script, input-driven, playtest, and full agent-loop scenarios.

### Added — Cursor integration (`cursor-skills/`)

- **`godot-master` skill** — the engine knowledge router. Auto-triggers on Godot
  file edits; tells the agent which reference doc, specialist agent, or
  path-scoped rule to consult before suggesting any Godot API. Includes a
  decision matrix, subsystem routing table, anti-patterns, maintenance schedule,
  ownership table, and a smoke test.
- **`godot-sight` skill** — the runtime verification loop. Wraps the 12 MCP tools
  into a `VERIFY → RUN → SEE → ASSERT → STOP` core loop with proactive triggers,
  seven scenario playbooks (new feature, visual bug, script bug, UI polish,
  refactor, pre-commit, regression check), and a playtest YAML reference.
- **Five Godot specialist agent briefs** — `godot-specialist`, `godot-gdscript-specialist`,
  `godot-shader-specialist`, `godot-csharp-specialist`, `godot-gdextension-specialist`.
- **Four path-scoped Cursor rules** — `engine-code`, `gameplay-code`,
  `shader-code`, `ui-code`.

### Added — Engine reference library (`engine-reference/godot/`)

- **`VERSION.md`** — pinned to Godot 4.6 (released January 2026).
- **`breaking-changes.md`** — API breaks from 4.3 → 4.6.
- **`deprecated-apis.md`** — "use this not that" lookup table.
- **`current-best-practices.md`** — post-cutoff additions (variadic args,
  `@abstract`, `duplicate_deep`, dual-focus UI, Jolt physics default, etc.).
- **10 per-subsystem module docs** — `ui`, `rendering`, `physics` (3D),
  `physics-2d` (NEW), `input`, `audio`, `animation`, `networking`, `navigation`,
  `editor-tooling` (NEW). Each ≤150 lines, "Last verified" dated, with official
  Godot 4.6 docs URLs as citations.

### Fixed (silent-lie production bugs)

- **`screenshot` step in playtest YAML now actually captures a PNG.** Previous
  behavior was a silent no-op: the step returned `ok: True` without contacting
  the bridge, decoding any image, or writing any file. The result envelope's
  `screenshots: []` array stayed empty and the markdown report didn't mention
  screenshots. Now the supervisor calls `screenshot.capture` over the bridge,
  decodes the base64 payload, and writes
  `<.godot_sight/runs/<run-id>/screenshots/<NNN>_<name>.png>` (index-prefixed,
  collision-free, name-sanitized). The path is appended to
  `result.screenshots` and listed in the report's `## Evidence` section. Two
  new pytests assert the PNG lands on disk and that bridge errors fail the
  step loudly. The `run_step` signature now takes `index` and `run_dir`.
- **`verify` no longer silently reports success on projects with parse
  errors.** Godot's `--headless --quit` exits with code `0` even when stderr
  contains `SCRIPT ERROR: Parse Error: ...`. The previous logic only checked
  exit code, so broken scripts passed verification. The classifier now scans
  the log stream regardless of exit code, parses Godot's structured
  `SCRIPT ERROR: ... \n at: GDScript::reload (res://path.gd:LINE)` format,
  and emits structured errors with `file` / `line` fields. Two previously
  failing `test_reports.py` tests now pass.
- **`godot_sight_get_runtime_state` no longer aliases `report latest`.** The
  MCP tool was wired to `["report", "latest"]`, so calling it returned the
  most recent run-dir report instead of the live managed-process state.
  There is now a proper `runtime-state` supervisor subcommand that reads
  `.godot_sight/runtime.json`, probes the recorded PID with a cross-platform
  liveness check (`os.kill(pid, 0)` on POSIX, `tasklist /FI` on Windows —
  Python's `os.kill` on Windows would otherwise kill the target via
  `TerminateProcess`), and returns `process.running` plus a stale-PID
  warning when the game has exited. Four new pytests cover the four states
  (no managed process, alive PID, stale PID, corrupt runtime.json).
- **`godot_sight_latest_report` no longer returns `null` for
  `result_json_path` / `logs_path` after a playtest.** Verify writes
  `report.md` + `result.json` + `logs.txt` next to each other, but playtest
  used to write only `report.md`. `find_latest_report` selected the most
  recent `report.md`, then checked for sibling `result.json` / `logs.txt`
  and returned `null` paths when they weren't there. Playtest now writes
  a structured `result.json` (full playtest result envelope plus errors)
  and a `logs.txt` containing a header plus the tail of the managed Godot
  process's logs (looked up via `runtime.json`). One new regression test
  (`test_report_latest_returns_non_null_paths_after_playtest`) asserts both
  paths are populated and on disk.

### Added (full playtest contract implementation)

Four step kinds that were previously listed in the contract but unimplemented
are now fully shipping, each with a passing + failing test case:

- **`mouse_click: { x, y, button? }`** — new `input.mouse_click` bridge endpoint
  synthesises an `InputEventMouseButton` press + release at viewport
  coordinates. `button` is one of `left`, `right`, `middle` (default `left`).
- **`assert_node_visible: { path }`** — bridge `_serialize_node` now emits
  `visible` and `visible_in_tree` for any `CanvasItem` subclass. Supervisor
  asserts both true. Fails clearly if the node isn't a CanvasItem at all.
- **`assert_text_contains: { path, text }`** — bridge emits `text` for any
  node with a String-typed `text` property (Label / Button / LineEdit /
  TextEdit / RichTextLabel / subclasses). Supervisor does a substring check.
- **`assert_position_changed: { path, within_ms, min_delta?, global? }`** —
  bridge emits `position` + `global_position` for Node2D / Control. Supervisor
  takes an initial snapshot, polls the scene tree every ~100 ms until the
  euclidean delta meets `min_delta` (default `1.0`) or `within_ms` elapses.

All four are exercised by passing + failing tests in
`packages/supervisor/tests/test_playtest.py`. The contract doc
(`docs/features/playtest-contract.md`) now describes the complete shipping
behaviour, including the additional scene-tree serialisation fields.

### Verified

- All 12 MCP tools tested end-to-end on Cursor with Godot 4.6.1 on Windows.
- **Full test matrix: 60/60 Python supervisor tests + 7/7 Node MCP server tests
  passing in source repo.** In the distributed copy: 58 pass + 2 skip (the two
  skipped tests assert dev-process state in `STATUS.md`, which only exists
  upstream; they skip cleanly with `@pytest.mark.skipif`).
- All linked paths in skills + reference library resolve.
- No linter errors across any markdown / skill / config file.
- Bridge addon works correctly in non-`@tool` mode (lifecycle bug fixed: plugin
  script + runtime script split into two files).
- All 8 playtest step kinds in the contract are implemented and tested. No
  silent lies; no "documented but unimplemented" gaps.

### Known limitations

- Bridge / supervisor / MCP server tested on Windows 10 with Node.js 24, Python
  3.11, Godot 4.6.1. macOS / Linux installation paths are documented but not
  smoke-tested in this release.
- Engine reference library is Godot-only. Unity / Unreal references are scoped
  for future releases.
