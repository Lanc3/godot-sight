# Playwrite Capture And Replay

Status: accepted

Godot Sight will model human-recorded gameplay as a separate **playwrite** artifact rather than writing raw recordings directly into regression playtests. Capture happens inside the launched Godot runtime, not through global OS input hooks, and replay is executed by the Godot bridge so event timing stays close to the engine frame loop. A playwrite becomes durable regression evidence only through promotion into a wrapper playtest that replays the approved trace and adds assertions or evidence checkpoints.

## Considered Options

- Capture inside Godot versus global desktop capture. Godot-only capture keeps the feature inside the existing localhost bridge security model and avoids keylogger-like behavior.
- Separate playwrite files versus direct playtest YAML. Separate `.playwrite.yml` files keep raw input traces distinct from assertion-rich regression tests.
- Wrapper playtests versus inlining every input event. Wrapper playtests make promoted tests reviewable while preserving the raw trace for replay.

## Consequences

Playwrites are useful for reproducing human navigation, but a raw playwrite is not treated as equivalent to a regression test. Promotion requires successful replay plus at least one assertion or evidence checkpoint. Interactive replay uses a user-facing guard to reduce input contamination, while automation may opt into noninteractive replay explicitly.
