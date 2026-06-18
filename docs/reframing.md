# Reframing

Reframing is the process of changing the design problem when evidence reveals that the original frame is wrong or too narrow.

## Outcome types

```text
accept:
    evidence supports direction strongly enough to continue production work.

iterate:
    same frame, adjust implementation, tuning, feedback, or scope.

reject:
    concept failed and revealed no promising anomaly.

reframe:
    evidence revealed a better problem or more interesting player behavior.
```

## Reframe triggers

```text
- Human uses the mechanic differently than expected.
- Telemetry shows a different core loop emerging.
- A failure mode is more interesting than the intended mechanic.
- The UI teaches a different mental model than the design intended.
- A degenerate strategy is actually fun.
- The original design pillar no longer matches observed play.
```

## ReframeProposal schema sketch

```yaml
schema_version: sight.reframe_proposal.v1
reframe_id: reframe_dash_bait_001
session_id: session_dash_refresh_2026_06_12
source_experiment_id: exp_momentum_debt_001
original_frame: Make dash combat feel faster.
observed_anomaly: Player used dash mostly to bait enemy attacks.
failed_assumptions:
  - Dash value comes from speed.
new_frame: Dash is enemy-commitment manipulation.
new_design_question: How can movement abilities let the player compose enemy mistakes?
new_design_pillars:
  - Movement creates enemy commitments.
  - Risk is readable before punishment.
next_experiments:
  - Dash leaves false afterimage target.
  - Enemy whiff creates vulnerability window.
  - Dash debt transfers to enemy on miss.
```

## Rule

Reframing is not failure. It is one of the main outputs of creative experimentation.
