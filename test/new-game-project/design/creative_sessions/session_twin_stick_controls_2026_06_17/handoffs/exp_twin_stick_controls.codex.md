# Codex Handoff: exp_twin_stick_controls

Implement the minimum playable slice described by the DesignExperiment.

## Selected Direction

Use a restrained arcade-control slice:

- W/A/S/D drive smooth acceleration and deceleration.
- Mouse movement updates the aim point and rotates the player marker toward it.
- Right click emits a visible fire pulse and increments an observable shot count.

This direction was selected over heavier variants with recoil, ammo, enemies, or
commitment windows because the empty project harness needs a low-cost, highly
legible movement proof before combat rules are introduced.

## Implementation Notes

- Keep all gameplay code in `res://scripts/main.gd`.
- Keep the scene as `res://main.tscn`.
- Use only Godot input events and the Godot Sight bridge; do not use OS-level
  input capture.
- Preserve observable HUD text for Sight playtest assertions.

## Required Evidence

- `godot-sight verify --json` succeeds.
- `godot-sight run --scene res://main.tscn --json` succeeds.
- `godot-sight playtest --file playtests/creative/exp_twin_stick_controls.yml --json` succeeds.
- `godot-sight playwrite replay --file playtests/creative/exp_twin_stick_controls.playwrite.yml --json` succeeds and managed logs include `TwinStickEvidence: moved`.
- Telemetry events in the telemetry plan are explicitly deferred until the
  Godot-side SightTelemetry API exists in this harness.

## Decision Pressure

- Iterate if the mechanic works but feedback is unclear.
- Reject if the minimum scene cannot prove the hypothesis.
- Reframe if evidence shows a different player behavior is more interesting.
