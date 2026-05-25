# Acceptance Gates

Every slice has its own gate. The whole product also has a final release gate.

## Per-Slice Gate

A slice is complete only when:

- failing test was written first
- implementation passes the test
- relevant CLI/API path works
- structured JSON output is validated
- docs are updated
- `STATUS.md` is updated

## Release Gate

Run:

```bash
python -m pytest packages/supervisor/tests
npm test --workspace packages/mcp-server
godot-sight doctor --json
godot-sight verify --project examples/minimal_project --json
godot-sight run --project examples/minimal_project --scene res://main.tscn --json
godot-sight scene-tree --project examples/minimal_project --json
godot-sight screenshot --project examples/minimal_project --json
godot-sight input --project examples/minimal_project --action ui_accept --duration-ms 100 --json
godot-sight playtest --project examples/minimal_project --file examples/playtests/smoke.yml --json
godot-sight report latest --project examples/minimal_project --json
```

All commands must succeed or produce an expected, documented failure result with structured evidence.
