# Evidence Analysis: exp_factory_telemetry

Functional status: failed
Confidence: inconclusive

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
- telemetry event observed: feedback_shown
- telemetry event observed: mechanic_triggered
- telemetry event observed: player_position_changed
- telemetry event observed: right_click_fired
- telemetry event observed: shot_feedback_visible

## Unproven Claims
- feature playtest did not pass
- telemetry events missing: aim_updated, experiment_started, movement_feedback_shown

## Telemetry
- Status: success
- Events: 6
- Event: feedback_shown
- Event: mechanic_triggered
- Event: player_position_changed
- Event: right_click_fired
- Event: shot_feedback_visible
- Missing event: aim_updated
- Missing event: experiment_started
- Missing event: movement_feedback_shown
