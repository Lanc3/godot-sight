# Runtime Evidence Loop

## Existing Godot Sight loop

```text
EDIT → VERIFY → RUN → SEE → ASSERT → STOP
```

Meaning:

```text
VERIFY: parse/load check
RUN: launch target scene
SEE: scene tree + screenshot
ASSERT: playtest or evidence checkpoint
STOP: release managed process and bridge port
```

## Creative loop

```text
HYPOTHESIS
→ EXPERIMENT
→ IMPLEMENT
→ VERIFY
→ RUN
→ SEE
→ PLAYTEST
→ ANALYZE
→ REFRAME/DECIDE
```

## Runtime evidence categories

```text
Functional evidence:
    project verifies, scene launches, nodes exist, no runtime errors

Visual evidence:
    screenshots, screenshot diff, UI visibility

Interaction evidence:
    input actions, mouse clicks, position changes, Playwrite replay

Dynamics evidence:
    telemetry events, event sequences, metric ranges, state transitions

Human evidence:
    Playwrite capture, post-play notes, checkpoint selection
```

## Rule

Sight Creative should distinguish functional success from design success.

A project can verify and playtest green while the design hypothesis remains unproven.
