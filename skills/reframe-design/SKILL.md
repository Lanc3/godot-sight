---
name: reframe-design
description: Use when prototype evidence, playtest behavior, telemetry, or human Playwrite data reveals that the original design problem is wrong or too narrow. Produces a ReframeProposal and new experiments.
argument-hint: "[evidence-path-or-session]"
user-invocable: true
allowed-tools: Read, Glob, Grep, Shell, CallMcpTool, AskQuestion
---

# Reframe Design

Use this skill when the experiment reveals a better question than the one originally asked.

## Distinguish outcomes

- **Iterate**: same frame, adjust implementation or tuning.
- **Reject**: idea failed and revealed no promising anomaly.
- **Reframe**: evidence reveals a different design problem or a more interesting player behavior.

## Required reframe artifact

Create:

```text
/design/creative_sessions/<session_id>/reframe-report.md
```

With:

```yaml
original_frame:
observed_anomaly:
failed_assumptions:
new_frame:
new_design_question:
new_design_pillars:
next_experiments:
decision_needed:
```

## Example

```yaml
original_frame: Make dash combat feel faster.
observed_anomaly: Player used dash mostly to bait enemy attacks.
new_frame: Dash is not movement. Dash is enemy-commitment manipulation.
new_design_question: How can movement abilities let the player compose enemy mistakes?
```
