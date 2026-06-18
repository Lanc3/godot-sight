# Scene/Test Plan: exp_factory_telemetry_final

- Target scene: `res://main.tscn`.
- project verifies
- target scene launches
- scene tree and screenshot evidence are captured
- deterministic feature playtest passes
- player position changes after replayed movement input
- movement is asserted in the same playtest that captures screenshot evidence
- aim state reflects replayed pointer coordinate
- right click produces observable fire state
- movement, aim, and fire are proven in one runtime evidence bundle
- The test must fail if the requested behavior is only represented by source code or generic HUD text.
