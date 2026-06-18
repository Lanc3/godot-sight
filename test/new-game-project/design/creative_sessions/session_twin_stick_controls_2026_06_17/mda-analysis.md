# MDA Analysis: Twin-Stick Controls

## Mechanics

- W/A/S/D are read as physical keys and translated into normalized movement.
- `PlayerMarker` accelerates toward the target velocity and decelerates smoothly.
- Mouse motion/right-click update the aim point, reticle, aim line, and facing.
- Right click increments `Shots` and flashes `FirePulse`.

## Dynamics

- Movement and aim are independent: the replayed W/D input moved the player while
  the mouse/right-click aim stayed pointed at the target coordinate.
- The empty harness can prove input plumbing and feedback, but not combat pressure.
- Runtime evidence showed movement, right-click state, and aim-coordinate state.

## Aesthetics

- Functional confidence is high: verify, scene launch, creative playtest, smoke
  playtest, and raw Playwrite replay all succeeded.
- Feel confidence is medium: acceleration is visible and non-teleporting, but
  smoothness still needs human play judgment in the running demo.
- Legibility is high for test purposes: HUD state and screenshots make aim/fire
  observable.

## Evidence

- Verify run: `20260617T115958Z-326aa45e`.
- Creative playtest run: `20260617T120011Z-61025a29`.
- Raw Playwrite replay run: `20260617T120018Z-12ecaf39`.
- Smoke playtest run: `20260617T120037Z-88717183`.
- Movement log: `TwinStickEvidence: moved player=(166.6,173.4) displacement=9.3 velocity=(99.0,-99.0)`.

## Failure Reassessment

Human review reported the experiment as a failed test. That changes the design
status from accepted to iterate/reframe.

What the evidence actually proved:

- The scene launched.
- Right click changed HUD text to `Shots: 1`.
- A raw Playwrite replay produced a movement log.

What the evidence did not prove:

- A visibly working top-down shooter control loop.
- Movement, aim, and firing working together in the same observed runtime state.
- A persistent or legible shooting action; the screenshot after right click does
  not show a clear projectile or fire result.
- Human play feel.

The original acceptance was therefore too broad. The evidence supported input
plumbing, not the requested playable feature.

## Revised Recommendation

Iterate. The next experiment should define a stricter pass/fail loop before
implementation: one evidence run must hold W/A/S/D, aim at a target coordinate,
right-click fire, then assert and screenshot the resulting player displacement,
aim direction, and visible projectile or shot trace in the same runtime state.
