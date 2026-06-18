# Design Experiment Contract

A DesignExperiment turns a ConceptCard into a testable Godot experiment.

## Required fields

```yaml
schema_version: sight.design_experiment.v1
experiment_id: exp_momentum_debt_001
session_id: session_dash_refresh_2026_06_12
concept_id: concept_momentum_debt_001

hypothesis: >
  A delayed movement cost creates more combat tension and mastery than an immediate dash cooldown.

target_aesthetics:
  speed: 0.90
  tension: 0.75
  mastery: 0.70
  frustration_max: 0.40

scene:
  path: res://experiments/momentum_debt/MomentumDebtArena.tscn

implementation_plan:
  files_expected:
    - res://experiments/momentum_debt/MomentumDebtArena.tscn
    - res://scripts/player/MomentumDebtDash.gd
    - res://scripts/ui/DebtMeter.gd
  codex_tasks:
    - Add dash input action if missing.
    - Add MomentumDebtDash component.
    - Add visible debt meter.
    - Add telemetry events.
    - Add playtest YAML.

runtime_evidence:
  verify_project: true
  run_scene: true
  screenshots:
    - opening_state
    - after_dash
    - debt_repayment_window
  playtests:
    - playtests/creative/exp_momentum_debt_001.yml

telemetry_requirements:
  required_events:
    - dash_started
    - momentum_debt_added
    - debt_repayment_started
    - hit_during_debt_window

success_criteria:
  functional:
    - project verifies
    - scene launches
    - player node exists
    - debt meter visible
    - dash changes player position
  experiential_proxy:
    - debt meter changes after dash
    - hit during debt produces different result
    - no new runtime errors
  human:
    - player can explain the mechanic after one attempt
    - player voluntarily uses dash twice in capture

failure_criteria:
  - scene fails to launch
  - player cannot trigger dash
  - debt state is invisible
  - runtime errors occur

reframe_triggers:
  - players use dash only for escape
  - debt is fun only for traversal
  - penalty feels better when applied to enemies
```

## Rule

A DesignExperiment is not a production feature. It is a minimum playable slice designed to produce evidence quickly.
