# Reframe Report: Twin-Stick Controls Failure

## Original Question

Add smooth top-down twin-stick shooter controls using W/A/S/D, mouse movement,
and right click.

## Failure

The experiment produced input plumbing and HUD assertions, but not convincing
evidence of a working playable shooter control loop.

## Evidence Gap

- The creative playtest screenshot showed `Moved: no`.
- The creative playtest asserted right-click HUD text, not an actual shot.
- Movement evidence came from a separate Playwrite replay log, not from a
  visible post-interaction scene state.
- Playwrite replay stopped the managed runtime before post-replay assertions
  could inspect the result.

## Reframed Question

How can the harness prove a playable top-down shooter control loop in one visible
runtime state: sustained W/A/S/D movement, mouse-facing aim, and a persistent
right-click shot or projectile?

## Next Experiment Requirements

- Add durable shot feedback, such as a projectile or line that persists long
  enough for screenshot evidence.
- Add a test seam that can hold key down/up events and assert after replay
  without stopping the scene first.
- Require screenshot evidence where the player has moved, the aim indicator
  points toward the target, and the shot effect is visible.
- Treat human play review as required before recording an accepted decision.
