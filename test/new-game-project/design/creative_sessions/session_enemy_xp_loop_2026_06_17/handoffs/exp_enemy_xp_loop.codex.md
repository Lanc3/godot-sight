# Codex Handoff: exp_enemy_xp_loop

Implement the minimum playable slice described by the DesignExperiment.

## Feature Slice

- Add visible enemies with health bars.
- Right-click shots damage and defeat enemies.
- Defeated enemies drop XP pickups.
- The player can pick up XP and level up after three XP.
- HUD must expose stable `XP:` and `Level:` text for Godot Sight assertions.
- Telemetry must include combat/progression events: `enemy_hit`,
  `enemy_defeated`, `xp_drop_spawned`, `xp_picked_up`, and
  `player_leveled_up`.

## Required Evidence

- `godot-sight verify --json` succeeds.
- `godot-sight run --scene res://main.tscn --json` succeeds.
- Scene tree, screenshot, logs, and latest report are collected.
- `godot-sight playtest --file playtests/creative/exp_enemy_xp_loop.yml --json` succeeds.
- The playtest asserts enemy health bars, defeated enemy state, XP pickups,
  player level-up, and telemetry.
- Telemetry events in the telemetry plan are emitted or explicitly marked unavailable.

## Decision Pressure

- Iterate if the mechanic works but feedback is unclear.
- Reject if the minimum scene cannot prove the hypothesis.
- Reframe if evidence shows a different player behavior is more interesting.
