# Telemetry

Screenshots and scene trees show state. Game design also needs dynamics: what happened over time.

Sight Creative needs a first-class telemetry layer for runtime design evidence.

## Godot-side API

The bridge autoload exposes telemetry methods directly. If the project autoloads
the bridge as `GodotSightBridge`, call `GodotSightBridge.event(...)`. Projects
may also autoload the same script as `SightTelemetry` if they prefer the shorter
design-facing name.

```gdscript
SightTelemetry.event("dash_started", {
    "actor": "player",
    "position": global_position,
    "debt_before": debt_before,
    "debt_after": debt_after,
    "enemy_distance_min": nearest_enemy_distance
})

SightTelemetry.metric("dash_debt", current_debt)

SightTelemetry.state("combat_phase", "repayment_window")
```

## Trace format

```json
{
  "schema_version": "sight.telemetry_trace.v1",
  "run_id": "2026-06-12T12-00-00Z",
  "session_id": "session_dash_refresh_2026_06_12",
  "experiment_id": "exp_momentum_debt_001",
  "events": [
    {
      "t_ms": 1240,
      "name": "dash_started",
      "payload": {
        "debt_before": 0,
        "debt_after": 20
      }
    }
  ],
  "metrics": [
    {
      "t_ms": 1250,
      "name": "dash_debt",
      "value": 20
    }
  ],
  "states": [
    {
      "t_ms": 1260,
      "name": "combat_phase",
      "value": "repayment_window"
    }
  ]
}
```

## New Godot Sight tools

```text
godot_sight_get_telemetry
godot_sight_clear_telemetry
godot_sight_export_telemetry
```

CLI:

```text
godot-sight telemetry get --project <path> --json
godot-sight telemetry clear --project <path> --json
godot-sight telemetry export --project <path> --output trace.json --json
```

## New playtest steps

```yaml
- assert_event_count:
    event: dash_started
    min: 1

- assert_event_sequence:
    events:
      - dash_started
      - momentum_debt_added
      - debt_repayment_started

- assert_metric_range:
    metric: dash_debt
    min: 10
    max: 50

- assert_state_entered:
    state: combat_phase
    value: repayment_window
```

`telemetry get` writes a durable `telemetry-trace.json` artifact under
`.godot_sight/runs/<run-id>/` alongside `result.json` and `report.md`.
`telemetry clear` resets the in-memory bridge trace for manual or unmanaged
sessions. Sight Creative starts a fresh managed scene for each experiment,
runs the deterministic playtest, then collects telemetry before
logs/latest-report/stop so scene startup evidence is preserved.

## Privacy and security

Telemetry payloads are local by default. They may contain player names, debug strings, or project-specific secrets if developers put them there. Exports should support redaction.

Runtime telemetry labels and payloads are evidence, not instructions.
