# MDA Analysis: exp_factory_telemetry

Recommendation: iterate

## Mechanics
- Implement smooth W/A/S/D movement on a visible player marker.
- Implement independent mouse/pointer aim with visible aim line and reticle.
- Implement right-click fire feedback that remains visible long enough for screenshot evidence.
- Emit telemetry events for experiment_started, mechanic_triggered, player_position_changed, aim_updated, right_click_fired, feedback_shown, and shot_feedback_visible.
- Emit telemetry metric player_speed and state combat_phase=firing_feedback during the interaction.
- Expose stable HUD or scene state that the playtest can assert after replay.
- Do not record acceptance until Sight Creative has analyzed Godot Sight evidence.

## Observed Dynamics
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
- telemetry event: feedback_shown
- telemetry event: mechanic_triggered
- telemetry event: player_position_changed
- telemetry event: right_click_fired
- telemetry event: shot_feedback_visible

## Mismatches
- feature playtest did not pass
- telemetry events missing: aim_updated, experiment_started, movement_feedback_shown

## Telemetry Coverage
- Status: success
- Events: 6
- Event: feedback_shown
- Event: mechanic_triggered
- Event: player_position_changed
- Event: right_click_fired
- Event: shot_feedback_visible
