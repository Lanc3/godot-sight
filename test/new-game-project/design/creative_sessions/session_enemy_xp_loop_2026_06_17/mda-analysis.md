# MDA Analysis: exp_enemy_xp_loop

Recommendation: accept

## Mechanics
- Implement smooth W/A/S/D movement on a visible player marker.
- Implement independent mouse/pointer aim with visible aim line and reticle.
- Implement right-click fire feedback that remains visible long enough for screenshot evidence.
- Add three visible enemies with health bars near the combat lane.
- Make right-click shots damage enemies, defeat them, and leave visible defeated state.
- Spawn XP drops from defeated enemies, let the nearby player pick them up, and level the player after three XP.
- Expose XP and level HUD text that Godot Sight can assert.
- Emit telemetry events for experiment_started, mechanic_triggered, player_position_changed, movement_feedback_shown, aim_updated, right_click_fired, feedback_shown, and shot_feedback_visible.
- Emit telemetry events for enemy_hit, enemy_defeated, xp_drop_spawned, xp_picked_up, and player_leveled_up.
- Emit telemetry metric player_speed and state combat_phase=firing_feedback during the interaction.
- Emit telemetry metrics xp_total and player_level plus state progression_state=level_up.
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
- enemies expose visible health bars before combat
- defeated enemies drop XP
- the player picks up enough XP to level up
- telemetry trace collected
- telemetry event observed: aim_updated
- telemetry event observed: enemy_defeated
- telemetry event observed: enemy_hit
- telemetry event observed: enemy_wave_spawned
- telemetry event observed: experiment_started
- telemetry event observed: feedback_shown
- telemetry event observed: mechanic_triggered
- telemetry event observed: movement_feedback_shown
- telemetry event observed: player_leveled_up
- telemetry event observed: player_position_changed
- telemetry event observed: right_click_fired
- telemetry event observed: shot_feedback_visible
- telemetry event observed: xp_drop_spawned
- telemetry event observed: xp_picked_up
- telemetry event: aim_updated
- telemetry event: enemy_defeated
- telemetry event: enemy_hit
- telemetry event: enemy_wave_spawned
- telemetry event: experiment_started
- telemetry event: feedback_shown
- telemetry event: mechanic_triggered
- telemetry event: movement_feedback_shown
- telemetry event: player_leveled_up
- telemetry event: player_position_changed
- telemetry event: right_click_fired
- telemetry event: shot_feedback_visible
- telemetry event: xp_drop_spawned
- telemetry event: xp_picked_up

## Mismatches
- Human taste and player-feel still require explicit review before final acceptance.

## Telemetry Coverage
- Status: success
- Events: 31
- Event: aim_updated
- Event: enemy_defeated
- Event: enemy_hit
- Event: enemy_wave_spawned
- Event: experiment_started
- Event: feedback_shown
- Event: mechanic_triggered
- Event: movement_feedback_shown
- Event: player_leveled_up
- Event: player_position_changed
- Event: right_click_fired
- Event: shot_feedback_visible
- Event: xp_drop_spawned
- Event: xp_picked_up
