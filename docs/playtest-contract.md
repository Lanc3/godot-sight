# Playtest Contract

Godot Sight playtests are deterministic YAML files describing waits, inputs, and assertions against a running Godot scene.

## Current step kinds

```text
wait_ms
input_action
assert_node_exists
screenshot
mouse_click
assert_node_visible
assert_text_contains
assert_position_changed
assert_event_count
assert_event_sequence
assert_metric_range
assert_state_entered
```

## Top-level schema

```yaml
name: <string>
scene: res://path/to/scene.tscn
timeout_ms: 15000
steps:
  - wait_ms: 500
  - assert_node_exists:
      path: /root/Main/Player
```

## Standard creative experiment skeleton

```yaml
name: exp_momentum_debt_001
scene: res://experiments/momentum_debt/MomentumDebtArena.tscn
timeout_ms: 30000
steps:
  - wait_ms: 500
  - assert_node_exists:
      path: /root/MomentumDebtArena/Player
  - assert_node_visible:
      path: /root/MomentumDebtArena/HUD/DebtMeter
  - screenshot:
      name: opening_state
  - input_action:
      action: dash
      duration_ms: 100
  - wait_ms: 250
  - assert_position_changed:
      path: /root/MomentumDebtArena/Player
      within_ms: 1000
      min_delta: 4.0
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
  - screenshot:
      name: after_dash
```

`assert_position_changed` compares against the node's first-seen position from
earlier scene-tree assertions when one exists. If the playtest has not observed
that node yet, the assertion snapshots the position at the start of the step and
polls for future movement.

## Remaining planned creative step kinds

```text
assert_property
wait_for_signal
assert_signal_fired
assert_no_new_errors
assert_screenshot_changed
```

## Rule

`run_playtest` does not launch the scene. Creative experiment runners must call `run_scene` first.
