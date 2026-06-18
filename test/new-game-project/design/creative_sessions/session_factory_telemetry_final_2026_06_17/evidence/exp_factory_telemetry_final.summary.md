# Evidence Analysis: exp_factory_telemetry_final

Functional status: success
Confidence: runtime_verified

## Proven Claims
- project verifies
- target scene launches
- scene tree and screenshot evidence are captured
- deterministic feature playtest passes
- player position changes after replayed movement input
- movement is asserted in the same playtest that captures screenshot evidence
- aim state reflects replayed pointer coordinate
- right click produces observable fire state
- movement, aim, and fire are proven in one runtime evidence bundle
- telemetry trace collected
- telemetry event observed: aim_updated
- telemetry event observed: experiment_started
- telemetry event observed: feedback_shown
- telemetry event observed: mechanic_triggered
- telemetry event observed: movement_feedback_shown
- telemetry event observed: player_position_changed
- telemetry event observed: right_click_fired
- telemetry event observed: shot_feedback_visible

## Unproven Claims

## Telemetry
- Status: success
- Events: 9
- Event: aim_updated
- Event: experiment_started
- Event: feedback_shown
- Event: mechanic_triggered
- Event: movement_feedback_shown
- Event: player_position_changed
- Event: right_click_fired
- Event: shot_feedback_visible
