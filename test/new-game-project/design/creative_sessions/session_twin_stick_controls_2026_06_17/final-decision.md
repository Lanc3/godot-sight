# Design Decision: Twin-Stick Control Baseline

Decision: accept as the demo control baseline.

Accepted concept: `concept_direct_responsive_wasd_mouse_001`.

Reasoning:

- It matches the requested W/A/S/D movement, mouse aim, and right-click action.
- It preserves the empty-project harness while making movement and fire intent
  visible to Godot Sight.
- It produced passing runtime evidence for verify, run, playtest, Playwrite
  replay, logs, screenshots, and smoke coverage.

Evidence:

- `playtests/creative/exp_twin_stick_controls.yml` passed in run
  `20260617T120011Z-61025a29`.
- `playtests/creative/exp_twin_stick_controls.playwrite.yml` replayed 12 events
  in run `20260617T120018Z-12ecaf39` with no contamination.
- Managed logs recorded W/D movement:
  `TwinStickEvidence: moved player=(166.6,173.4) displacement=9.3 velocity=(99.0,-99.0)`.
- The updated smoke playtest passed in run `20260617T120037Z-88717183`.

Caveat:

This decision accepts the control foundation, not final player feel. A later
human playtest should tune acceleration, deceleration, aim-line length, and fire
feedback once there is a combat target or arena context.
