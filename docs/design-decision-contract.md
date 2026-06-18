# Design Decision Contract

A DesignDecision records whether a creative direction was accepted, rejected, iterated, or reframed.

## Required fields

```yaml
schema_version: sight.design_decision.v1
decision_id: decision_momentum_debt_001
session_id: session_dash_refresh_2026_06_12
experiment_id: exp_momentum_debt_001
status: iterate
accepted_by: human
created_at: 2026-06-12T00:00:00Z

evidence_summary:
  verify_project: success
  run_scene: success
  playtest: success
  screenshots: 3
  telemetry_events:
    dash_started: 4
    momentum_debt_added: 4

reasoning:
  - Mechanic is functional.
  - Debt meter is visible.
  - Player used dash voluntarily.
  - Legibility remains weak.

rejected_alternatives:
  - concept_stamina_dash_refresh_002
  - concept_iframe_dash_003

next_steps:
  - Improve feedback during repayment window.
  - Prototype enemy response to player debt.
```

## Status values

```text
accepted
rejected
iterate
reframe
```

## Rule

Accepted creative direction must be explicit. Do not silently accept based only on an agent recommendation.
