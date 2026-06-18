# Codex Handoff: exp_enemy_xp_feature_spec_codex_v2

Implement the minimum playable slice described by the DesignExperiment.

## Required Evidence

- `godot-sight verify --json` succeeds.
- `godot-sight run --scene res://main.tscn --json` succeeds.
- Scene tree, screenshot, logs, and latest report are collected.
- `godot-sight playtest --file playtests/creative/exp_enemy_xp_feature_spec_codex_v2.yml --json` succeeds.
- The playtest asserts the feature behavior, not only scene launch.
- Telemetry events in the telemetry plan are emitted or explicitly marked unavailable.

## Decision Pressure

- Iterate if the mechanic works but feedback is unclear.
- Reject if the minimum scene cannot prove the hypothesis.
- Reframe if evidence shows a different player behavior is more interesting.
