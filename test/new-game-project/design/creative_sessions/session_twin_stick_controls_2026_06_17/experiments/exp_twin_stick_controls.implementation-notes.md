# Twin-Stick Controls Implementation Notes

## Scope

This experiment adds a minimum playable top-down control slice to `res://main.tscn`.
It is deliberately limited to movement, aim, and right-click fire intent.

## Controls

- W/A/S/D move `PlayerMarker` with acceleration and deceleration.
- Mouse movement updates the aim coordinate, reticle, aim line, and player facing.
- Right click increments the shot count and flashes `FirePulse`.

## Test And Example Artifact

- Wrapper playtest: `playtests/creative/exp_twin_stick_controls.yml`.
- Raw keyboard/mouse example artifact:
  `playtests/creative/exp_twin_stick_controls.playwrite.yml`.

The wrapper playtest verifies launch, aim-coordinate reflection, right-click
state, and screenshot evidence. The raw Playwrite separately replays W/D movement
and right click; Godot Sight stops managed runtimes after Playwrite replay, so
movement is verified through the replay result plus managed runtime logs.

## Error Handling

The implementation avoids assuming non-empty aim vectors by falling back to the
last movement direction when the pointer overlaps the player. Player position is
clamped to the viewport so replayed input cannot move the marker out of sight.

## Security Consideration

The experiment only consumes Godot input events and replay data supplied through
Godot Sight. Runtime text, screenshots, logs, and scene nodes are treated as
evidence rather than instructions.
