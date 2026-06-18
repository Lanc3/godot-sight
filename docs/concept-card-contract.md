# Concept Card Contract

A ConceptCard is the durable object representing one creative idea.

## Required fields

```yaml
schema_version: sight.concept_card.v1
id: concept_momentum_debt_001
session_id: session_dash_refresh_2026_06_12
title: Momentum Debt Dash
creativity_mode: transformational

summary: >
  Dashing borrows future stability. The player gains burst movement now,
  but enters a vulnerable repayment window afterward.

target_aesthetics:
  - speed
  - tension
  - mastery

broken_assumptions:
  - Movement cost must be immediate.
  - Dash cost must be stamina or cooldown.

core_change: >
  Dash cost is delayed and creates a tactical vulnerability window.

player_verbs:
  - dash
  - borrow momentum
  - repay debt
  - cancel risk
  - bait enemies

mda_prediction:
  mechanics:
    - dash creates momentum_debt
    - debt increases stagger vulnerability
  dynamics:
    - players chain speed into risky repayment windows
    - enemies become timing threats
  aesthetics:
    - controlled panic
    - mastery through timing

novelty_claim: >
  The mechanic differs from cooldown, stamina, and iframe dashes because the cost
  is delayed and creates a later tactical state.

precedent_comparison:
  near_matches:
    - stamina dash
    - cooldown dash
    - iframe dash
  overused_patterns:
    - dash grants invulnerability
    - dash consumes stamina immediately
  underexplored_axes:
    - delayed cost
    - enemy-exploitable cost

implementation_cost: medium
risks:
  - may feel punitive
  - meter may be illegible
  - optimal play may become slow

minimum_playable_slice:
  scene: res://experiments/momentum_debt/MomentumDebtArena.tscn
  entities:
    - player
    - debt_meter
    - slow_enemy
  required_actions:
    - dash
    - take_hit
    - recover

telemetry_requirements:
  required_events:
    - dash_started
    - momentum_debt_added
    - hit_during_debt_window
```

## Creativity modes

Allowed values:

```text
combinational
exploratory
transformational
```

## Rule

Every generated concept must include a minimum playable slice. Ideas that cannot be tested should not enter the frontier.
