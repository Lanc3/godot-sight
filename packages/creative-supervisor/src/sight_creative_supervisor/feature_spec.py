from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .knowledge import load_cards, query_tokens, search_knowledge, summarize_card


@dataclass(frozen=True)
class AtomTemplate:
    id: str
    kind: str
    label: str
    triggers: tuple[str, ...]
    feature_tags: tuple[str, ...]
    design_intent: str
    player_verbs: tuple[str, ...]
    system_verbs: tuple[str, ...]
    card_ids: tuple[str, ...]
    codex_task: str
    runtime_evidence: tuple[str, ...]
    telemetry_events: tuple[str, ...]
    telemetry_metrics: tuple[str, ...]
    telemetry_states: tuple[dict[str, str], ...]
    visible_nodes: tuple[str, ...]
    playtest_assertions: tuple[str, ...]


ATOM_TEMPLATES = [
    AtomTemplate(
        id="actor.enemy",
        kind="actor",
        label="Enemy actor",
        triggers=("enemy", "enemies", "foe", "foes", "hostile", "target"),
        feature_tags=("combat_target",),
        design_intent="Create a visible combat target that can participate in the shooter loop.",
        player_verbs=("aim", "attack", "read"),
        system_verbs=("spawn", "target", "react"),
        card_ids=("pattern.weak_point", "pattern.wave_defense", "evidence.enemy_state_changed", "failure.enemy_sameness"),
        codex_task="Add visible enemies under a stable scene path so Godot Sight can assert they exist.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest"),
        telemetry_events=("enemy_wave_spawned",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main/Enemies/Enemy01",),
        playtest_assertions=("assert_node_exists",),
    ),
    AtomTemplate(
        id="ui.enemy_health_bar",
        kind="ui_feedback",
        label="Visible enemy health bar",
        triggers=("health", "hp", "healthbar", "healthbars"),
        feature_tags=("health_bar",),
        design_intent="Make enemy durability and damage state legible before and after combat.",
        player_verbs=("read", "aim", "commit"),
        system_verbs=("show", "update", "deplete"),
        card_ids=("pattern.health", "concept.feedback", "concept.legibility", "evidence.ui_text_visible", "failure.unclear_feedback"),
        codex_task="Add visible enemy health bars or health text that updates when enemies are hit or defeated.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest"),
        telemetry_events=("enemy_hit",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main/Enemies/Enemy01/HealthText",),
        playtest_assertions=("assert_text_contains",),
    ),
    AtomTemplate(
        id="mechanic.enemy_damage_defeat",
        kind="mechanic",
        label="Enemy damage and defeat",
        triggers=("damage", "hit", "hits", "defeat", "defeated", "kill", "killed"),
        feature_tags=("combat_target",),
        design_intent="Convert player attack into observable enemy state change.",
        player_verbs=("attack", "shoot", "confirm"),
        system_verbs=("damage", "defeat", "emit"),
        card_ids=("pattern.projectile", "evidence.damage_dealt", "evidence.enemy_state_changed", "failure.no_readable_consequence"),
        codex_task="Let player fire or attack reduce enemy health and mark enemies as defeated.",
        runtime_evidence=("run_playtest", "screenshot", "get_telemetry"),
        telemetry_events=("enemy_hit", "enemy_defeated"),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main/Enemies/Enemy01/HealthText",),
        playtest_assertions=("playwrite_replay", "assert_text_contains", "assert_event_count"),
    ),
    AtomTemplate(
        id="mechanic.xp_drop",
        kind="mechanic",
        label="XP drop from defeated enemy",
        triggers=("drop", "drops", "loot", "dropped"),
        feature_tags=("loot_drop", "xp_progression"),
        design_intent="Turn enemy defeat into a visible reward source.",
        player_verbs=("notice", "move", "collect"),
        system_verbs=("spawn", "grant", "signal"),
        card_ids=("pattern.loot_drop", "concept.reward", "concept.source", "evidence.reward_granted", "failure.weak_reward", "failure.unintended_exploit"),
        codex_task="Spawn visible XP drops from defeated enemies under a stable scene path.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("xp_drop_spawned",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main/XPDrops/XPDrop01",),
        playtest_assertions=("assert_node_exists", "assert_event_count"),
    ),
    AtomTemplate(
        id="mechanic.xp_pickup",
        kind="mechanic",
        label="XP pickup",
        triggers=("pick", "pickup", "pickups", "picked", "collect", "collects", "collected"),
        feature_tags=("pickup_resource", "xp_progression"),
        design_intent="Let the player convert a visible drop into owned progression resource.",
        player_verbs=("move", "collect", "confirm"),
        system_verbs=("detect", "collect", "increment"),
        card_ids=("pattern.resource_gathering", "concept.resource", "evidence.resource_gained", "failure.mechanic_ignored"),
        codex_task="Let nearby player collision or proximity collect XP drops.",
        runtime_evidence=("run_playtest", "screenshot", "get_telemetry"),
        telemetry_events=("xp_picked_up",),
        telemetry_metrics=("xp_total",),
        telemetry_states=(),
        visible_nodes=("/root/Main/XPDrops/XPDrop01",),
        playtest_assertions=("assert_text_contains", "assert_event_count", "assert_metric_range"),
    ),
    AtomTemplate(
        id="resource.xp",
        kind="resource",
        label="XP resource total",
        triggers=("xp", "experience", "resource", "reward"),
        feature_tags=("xp_progression", "pickup_resource"),
        design_intent="Represent XP as a measurable resource that can be gained and displayed.",
        player_verbs=("earn", "track", "anticipate"),
        system_verbs=("increase", "display", "threshold"),
        card_ids=("concept.resource", "concept.reward", "concept.source", "concept.sink", "evidence.resource_gained", "failure.resource_starvation", "failure.unintended_exploit"),
        codex_task="Track XP gained from pickups and expose it through HUD text and telemetry metrics.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("xp_picked_up",),
        telemetry_metrics=("xp_total",),
        telemetry_states=(),
        visible_nodes=("/root/Main/HUD/XPLabel",),
        playtest_assertions=("assert_text_contains", "assert_metric_range"),
    ),
    AtomTemplate(
        id="progression.level_threshold",
        kind="progression",
        label="Level threshold",
        triggers=("amount", "enough", "threshold", "after"),
        feature_tags=("level_up", "xp_progression"),
        design_intent="Define how much XP proves progression in the minimum playable slice.",
        player_verbs=("plan", "collect", "complete"),
        system_verbs=("count", "compare", "trigger"),
        card_ids=("concept.progression_loop", "concept.difficulty_curve", "evidence.meter_changed", "failure.progression_dead_end"),
        codex_task="Define an XP threshold and use the playtest path to reach it deterministically.",
        runtime_evidence=("run_playtest", "get_telemetry"),
        telemetry_events=("xp_picked_up",),
        telemetry_metrics=("xp_total",),
        telemetry_states=(),
        visible_nodes=("/root/Main/HUD/XPLabel",),
        playtest_assertions=("assert_metric_range", "assert_text_contains"),
    ),
    AtomTemplate(
        id="progression.player_level_up",
        kind="progression",
        label="Player level-up",
        triggers=("level", "levels", "levelup", "level-up", "leveling", "upgrade"),
        feature_tags=("level_up", "xp_progression"),
        design_intent="Convert enough collected XP into visible player progression.",
        player_verbs=("earn", "notice", "continue"),
        system_verbs=("level", "reset", "signal"),
        card_ids=("concept.progression_loop", "pattern.upgrade", "evidence.state_changed", "failure.power_creep", "failure.weak_reward"),
        codex_task="Increase player level after enough XP is collected and expose the change in HUD and telemetry.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("player_leveled_up",),
        telemetry_metrics=("player_level",),
        telemetry_states=({"state": "progression_state", "value": "level_up"},),
        visible_nodes=("/root/Main/HUD/LevelLabel",),
        playtest_assertions=("assert_text_contains", "assert_event_count", "assert_metric_range", "assert_state_entered"),
    ),
    AtomTemplate(
        id="content.weapon_upgrade_pool",
        kind="content",
        label="20-card weapon upgrade pool",
        triggers=("20", "twenty", "pool", "deck"),
        feature_tags=("weapon_upgrade", "upgrade_cards", "content_pool"),
        design_intent="Provide enough upgrade variety that level-up choices can rotate beyond one fixed option.",
        player_verbs=("compare", "plan", "anticipate"),
        system_verbs=("define", "sample", "track"),
        card_ids=(
            "pattern.upgrade",
            "concept.resource",
            "concept.reward",
            "concept.meaningful_choice",
            "evidence.feedback_shown",
            "failure.power_creep",
            "failure.dominant_strategy",
        ),
        codex_task="Define a deterministic pool of 20 named weapon upgrade cards with distinct effects or readable categories.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("upgrade_pool_created",),
        telemetry_metrics=("upgrade_pool_size",),
        telemetry_states=(),
        visible_nodes=("/root/Main/HUD/UpgradeDeckLabel",),
        playtest_assertions=("assert_text_contains", "assert_metric_range", "assert_event_count"),
    ),
    AtomTemplate(
        id="progression.weapon_upgrade_choice",
        kind="progression",
        label="Level-up weapon upgrade choice",
        triggers=("choose", "chosen", "choice", "select", "selected"),
        feature_tags=("weapon_upgrade", "upgrade_choice", "level_up"),
        design_intent="Turn each level-up into an explicit player decision instead of an automatic stat bump.",
        player_verbs=("choose", "compare", "commit"),
        system_verbs=("offer", "branch", "apply"),
        card_ids=(
            "concept.meaningful_choice",
            "concept.agency",
            "concept.expression",
            "pattern.upgrade",
            "evidence.choice_selected",
            "evidence.branch_diverged",
            "failure.dominant_strategy",
            "failure.unclear_feedback",
        ),
        codex_task="On each player level-up, present exactly 3 weapon upgrade choices and require one choice before the loop continues.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("upgrade_choices_presented", "upgrade_card_chosen"),
        telemetry_metrics=("upgrade_choices_available",),
        telemetry_states=(
            {"state": "upgrade_state", "value": "choosing"},
            {"state": "upgrade_state", "value": "chosen"},
        ),
        visible_nodes=("/root/Main/HUD/UpgradePanel", "/root/Main/HUD/UpgradePanel/Card1", "/root/Main/HUD/UpgradePanel/Card2", "/root/Main/HUD/UpgradePanel/Card3"),
        playtest_assertions=("assert_node_exists", "assert_text_contains", "assert_event_count", "assert_metric_range", "assert_state_entered"),
    ),
    AtomTemplate(
        id="mechanic.weapon_upgrade_apply",
        kind="mechanic",
        label="Chosen weapon upgrade applied",
        triggers=("weapon", "weapons", "upgrade", "upgrades"),
        feature_tags=("weapon_upgrade", "upgrade_choice", "combat_target"),
        design_intent="Make the selected upgrade visibly affect the shooter weapon state.",
        player_verbs=("choose", "notice", "use"),
        system_verbs=("apply", "modify", "signal"),
        card_ids=(
            "pattern.upgrade",
            "pattern.projectile",
            "concept.feedback",
            "concept.state",
            "evidence.state_changed",
            "evidence.damage_dealt",
            "failure.power_creep",
            "failure.no_readable_consequence",
        ),
        codex_task="Apply the chosen upgrade to readable weapon stats or behavior and expose the result in HUD and telemetry.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("weapon_upgraded",),
        telemetry_metrics=("weapon_damage",),
        telemetry_states=(),
        visible_nodes=("/root/Main/HUD/WeaponLabel", "/root/Main/HUD/UpgradeCountLabel"),
        playtest_assertions=("assert_text_contains", "assert_event_count", "assert_metric_range"),
    ),
    AtomTemplate(
        id="system.enemy_wave",
        kind="system",
        label="Simple enemy wave system",
        triggers=("wave", "waves", "wave_system", "encounter"),
        feature_tags=("enemy_wave", "combat_target", "difficulty_curve"),
        design_intent="Make combat repeat as a simple wave loop that can feed progression and upgrade choices.",
        player_verbs=("survive", "clear", "prepare"),
        system_verbs=("spawn", "complete", "escalate"),
        card_ids=(
            "pattern.wave_defense",
            "pattern.random_encounter",
            "concept.difficulty_curve",
            "concept.core_gameplay_loop",
            "evidence.enemy_state_changed",
            "evidence.loop_repeated",
            "failure.enemy_sameness",
            "failure.power_creep",
        ),
        codex_task="Add a simple enemy wave system that spawns a wave, marks it completed when enemies are defeated, and starts a next wave after upgrade choice.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("enemy_wave_started", "enemy_wave_completed"),
        telemetry_metrics=("current_wave",),
        telemetry_states=({"state": "wave_state", "value": "active"},),
        visible_nodes=("/root/Main/HUD/WaveLabel",),
        playtest_assertions=("assert_node_exists", "assert_text_contains", "assert_event_count", "assert_metric_range", "assert_state_entered"),
    ),
    AtomTemplate(
        id="ui.xp_level_hud",
        kind="ui_feedback",
        label="XP and level HUD feedback",
        triggers=("hud", "xp", "level", "levels", "levelup", "level-up"),
        feature_tags=("xp_progression", "level_up", "health_bar"),
        design_intent="Make reward and progression state legible without reading source code.",
        player_verbs=("read", "confirm", "anticipate"),
        system_verbs=("show", "update", "persist"),
        card_ids=("concept.feedback", "concept.legibility", "evidence.ui_text_visible", "evidence.feedback_shown", "failure.ui_clutter"),
        codex_task="Expose stable XP and level HUD text that Godot Sight can assert.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest"),
        telemetry_events=("feedback_shown",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main/HUD/XPLabel", "/root/Main/HUD/LevelLabel"),
        playtest_assertions=("assert_text_contains",),
    ),
    AtomTemplate(
        id="control.player_movement",
        kind="control",
        label="Player movement",
        triggers=("wasd", "move", "movement", "player", "twin", "stick"),
        feature_tags=("movement",),
        design_intent="Let the player reposition during the experiment.",
        player_verbs=("move", "steer", "position"),
        system_verbs=("move", "measure", "emit"),
        card_ids=("pattern.sprint", "concept.game_feel", "evidence.player_position_changed", "failure.input_frustration"),
        codex_task="Implement smooth player movement with a stable visible player node.",
        runtime_evidence=("run_playtest", "screenshot", "get_telemetry"),
        telemetry_events=("player_position_changed", "movement_feedback_shown"),
        telemetry_metrics=("player_speed",),
        telemetry_states=(),
        visible_nodes=("/root/Main/PlayerMarker",),
        playtest_assertions=("assert_position_changed", "assert_event_count", "assert_metric_range"),
    ),
    AtomTemplate(
        id="control.pointer_aim",
        kind="control",
        label="Pointer aim",
        triggers=("aim", "mouse", "pointer", "reticle"),
        feature_tags=("aim",),
        design_intent="Expose aiming direction as visible state.",
        player_verbs=("aim", "point", "read"),
        system_verbs=("update", "show", "emit"),
        card_ids=("pattern.lock_on", "concept.feedback", "evidence.state_changed", "failure.hidden_state"),
        codex_task="Implement pointer aim with visible aim line or reticle.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("aim_updated",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main/AimLine", "/root/Main/AimReticle"),
        playtest_assertions=("assert_node_exists", "assert_event_sequence"),
    ),
    AtomTemplate(
        id="control.space_dash_input",
        kind="control",
        label="Space key dash input",
        triggers=("dash", "dashes", "dodge", "evade", "space", "spacebar", "space bar"),
        feature_tags=("dash", "movement", "input", "affordance"),
        design_intent="Make dash a clear intentional input with an explicit ready, trigger, and recovery state.",
        player_verbs=("press", "commit", "recover"),
        system_verbs=("bind", "gate", "signal"),
        card_ids=(
            "pattern.dash",
            "concept.affordance",
            "concept.feedback",
            "operator.constrain_input",
            "evidence.mechanic_triggered",
            "evidence.feedback_shown",
            "failure.input_frustration",
            "failure.feedback_delay",
        ),
        codex_task="Bind dash to the Space key, expose dash readiness/recovery in visible HUD feedback, and avoid silent failure when dash is unavailable.",
        runtime_evidence=("run_playtest", "screenshot", "get_telemetry"),
        telemetry_events=("dash_input_pressed", "dash_available", "dash_feedback_shown"),
        telemetry_metrics=(),
        telemetry_states=({"state": "dash_state", "value": "ready"},),
        visible_nodes=("/root/Main/HUD/DashLabel",),
        playtest_assertions=("playwrite_replay", "assert_text_contains", "assert_event_count", "assert_state_entered", "screenshot"),
    ),
    AtomTemplate(
        id="movement.pointer_dash",
        kind="movement",
        label="Pointer-directed dash movement",
        triggers=("dash", "dashes", "dodge", "evade", "mouse direction", "pointer direction"),
        feature_tags=("dash", "movement", "aim", "game_feel"),
        design_intent="Move the player in a short readable burst toward the current pointer direction.",
        player_verbs=("aim", "dash", "reposition"),
        system_verbs=("sample", "move", "trail"),
        card_ids=(
            "pattern.dash",
            "concept.game_feel",
            "concept.feedback",
            "concept.legibility",
            "evidence.player_position_changed",
            "evidence.state_changed",
            "failure.bad_telegraph",
            "failure.input_frustration",
        ),
        codex_task="Implement a short player dash that samples the current mouse/pointer direction, moves the player a measurable distance, and leaves a visible dash trail or burst.",
        runtime_evidence=("run_playtest", "screenshot", "get_telemetry"),
        telemetry_events=("dash_started", "dash_completed", "dash_direction_sampled", "dash_feedback_shown"),
        telemetry_metrics=("dash_distance",),
        telemetry_states=({"state": "dash_state", "value": "completed"},),
        visible_nodes=("/root/Main/PlayerMarker", "/root/Main/AimReticle", "/root/Main/DashTrail"),
        playtest_assertions=("playwrite_replay", "assert_position_changed", "assert_text_contains", "assert_event_sequence", "assert_metric_range", "assert_state_entered", "screenshot"),
    ),
    AtomTemplate(
        id="ai.enemy_pursuit",
        kind="ai",
        label="Enemy pursuit AI",
        triggers=("ai", "follow", "follows", "following", "chase", "chases", "pursue", "pursuit"),
        feature_tags=("enemy_ai", "pursuit", "combat_pressure"),
        design_intent="Make enemies actively close distance to the player so pressure is visible and measurable.",
        player_verbs=("read", "kite", "escape"),
        system_verbs=("seek", "close", "measure"),
        card_ids=(
            "pattern.enemy_telegraph",
            "concept.feedback",
            "concept.legibility",
            "evidence.enemy_reacted",
            "evidence.enemy_state_changed",
            "failure.enemy_sameness",
            "failure.bad_telegraph",
        ),
        codex_task="Add enemy pursuit AI that moves enemies toward the player with stable telemetry proving distance or position changed.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("enemy_ai_follow_started", "enemy_player_distance_changed"),
        telemetry_metrics=("enemy_distance_to_player",),
        telemetry_states=({"state": "enemy_ai_state", "value": "following"},),
        visible_nodes=("/root/Main/Enemies/Enemy01", "/root/Main/HUD/SwarmLabel"),
        playtest_assertions=("assert_node_exists", "assert_position_changed", "assert_text_contains", "assert_event_count", "assert_metric_range", "assert_state_entered"),
    ),
    AtomTemplate(
        id="ai.enemy_swarm_steering",
        kind="ai",
        label="Enemy swarm steering",
        triggers=("swarm", "swarms", "swarming", "boids", "boid", "flock", "separation", "cohesion", "alignment", "steering"),
        feature_tags=("enemy_ai", "swarm", "boids", "readable_pressure"),
        design_intent="Make multiple enemies read as a coordinated swarm using simple separation and grouping pressure instead of identical stacking.",
        player_verbs=("read", "route", "survive"),
        system_verbs=("separate", "cohere", "steer"),
        card_ids=(
            "pattern.enemy_telegraph",
            "operator.make_enemy_use_player_mechanic",
            "concept.feedback",
            "concept.legibility",
            "evidence.enemy_reacted",
            "evidence.enemy_state_changed",
            "failure.enemy_sameness",
            "failure.visual_noise",
        ),
        codex_task="Add boids-like enemy swarm steering with separation so enemies follow the player without collapsing into one unreadable stack.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("enemy_swarm_steering_updated", "enemy_separation_applied", "swarm_feedback_shown"),
        telemetry_metrics=("swarm_spacing",),
        telemetry_states=({"state": "enemy_ai_state", "value": "swarming"},),
        visible_nodes=("/root/Main/Enemies/Enemy01", "/root/Main/Enemies/Enemy02", "/root/Main/HUD/SwarmLabel"),
        playtest_assertions=("assert_node_exists", "assert_position_changed", "assert_text_contains", "assert_event_count", "assert_metric_range", "assert_state_entered", "screenshot"),
    ),
    AtomTemplate(
        id="mechanic.right_click_fire",
        kind="mechanic",
        label="Right-click fire",
        triggers=("fire", "shoot", "shooter", "projectile", "right", "click"),
        feature_tags=("fire", "combat_target"),
        design_intent="Give the player an attack verb that can create observable consequence.",
        player_verbs=("fire", "attack", "commit"),
        system_verbs=("trigger", "damage", "feedback"),
        card_ids=("pattern.projectile", "evidence.mechanic_triggered", "evidence.damage_dealt", "failure.feedback_delay"),
        codex_task="Implement right-click fire feedback and connect it to the target interaction.",
        runtime_evidence=("run_playtest", "screenshot", "get_telemetry"),
        telemetry_events=("right_click_fired", "shot_feedback_visible"),
        telemetry_metrics=(),
        telemetry_states=({"state": "combat_phase", "value": "firing_feedback"},),
        visible_nodes=("/root/Main/FirePulse",),
        playtest_assertions=("assert_text_contains", "assert_event_count", "assert_state_entered"),
    ),
    AtomTemplate(
        id="experience.cause_effect_readability",
        kind="experience",
        label="Cause-and-effect readability",
        triggers=(),
        feature_tags=("production_quality", "player_feedback", "readability"),
        design_intent="Make the player able to perceive what caused the feature state change and what changed afterward.",
        player_verbs=("notice", "understand", "respond"),
        system_verbs=("frame", "sequence", "explain"),
        card_ids=(
            "concept.feedback",
            "concept.legibility",
            "concept.state",
            "evidence.state_changed",
            "evidence.event_sequence_occurred",
            "failure.unclear_feedback",
            "failure.hidden_state",
        ),
        codex_task="Add readable cause-and-effect feedback so the player can connect the triggering action, state change, and result without reading source code.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("state_change_feedback_shown",),
        telemetry_metrics=(),
        telemetry_states=({"state": "feedback_state", "value": "readable"},),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "assert_event_count", "assert_state_entered", "screenshot"),
    ),
    AtomTemplate(
        id="feedback.action_confirmation",
        kind="experience",
        label="Action confirmation feedback",
        triggers=(),
        feature_tags=("production_quality", "player_feedback", "game_feel"),
        design_intent="Confirm important player actions immediately with visible, audible, animated, or textual feedback.",
        player_verbs=("act", "confirm", "continue"),
        system_verbs=("acknowledge", "signal", "recover"),
        card_ids=(
            "concept.feedback",
            "concept.game_feel",
            "evidence.feedback_shown",
            "evidence.mechanic_triggered",
            "failure.feedback_delay",
            "failure.unclear_feedback",
        ),
        codex_task="Add immediate action-confirmation feedback for the feature's primary interaction and expose it through telemetry and screenshot evidence.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("action_confirmed",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "assert_event_count", "screenshot"),
    ),
    AtomTemplate(
        id="visual.feedback_effects",
        kind="visual_design",
        label="Visual feedback effects",
        triggers=(),
        feature_tags=("production_quality", "visual_feedback", "juice"),
        design_intent="Use visual effects, motion, color, or transition treatment to make the feature feel authored instead of placeholder-like.",
        player_verbs=("notice", "feel", "read"),
        system_verbs=("animate", "highlight", "transition"),
        card_ids=(
            "concept.feedback",
            "concept.game_feel",
            "evidence.feedback_shown",
            "failure.visual_noise",
            "failure.unclear_feedback",
        ),
        codex_task="Add at least one authored visual feedback effect for the feature, such as animation, flash, pulse, particle-like motion, color transition, or selected-state highlight.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("visual_feedback_effect_shown",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "assert_event_count", "screenshot"),
    ),
    AtomTemplate(
        id="ui.visual_hierarchy",
        kind="ux",
        label="UI visual hierarchy",
        triggers=(),
        feature_tags=("production_quality", "ui_ux", "readability"),
        design_intent="Make the most important feature state visually prominent, grouped, and easy to scan.",
        player_verbs=("scan", "compare", "decide"),
        system_verbs=("prioritize", "group", "label"),
        card_ids=(
            "concept.legibility",
            "concept.affordance",
            "concept.feedback",
            "evidence.ui_text_visible",
            "failure.ui_clutter",
            "failure.visual_noise",
        ),
        codex_task="Design the feature UI with clear visual hierarchy, spacing, grouping, labels, contrast, and a primary focus state instead of debug-style text only.",
        runtime_evidence=("scene_tree", "screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("ui_hierarchy_presented",),
        telemetry_metrics=(),
        telemetry_states=({"state": "ui_state", "value": "readable"},),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "assert_event_count", "assert_state_entered", "screenshot"),
    ),
    AtomTemplate(
        id="ux.interaction_affordance",
        kind="ux",
        label="Interaction affordance and recovery",
        triggers=(),
        feature_tags=("production_quality", "ui_ux", "affordance"),
        design_intent="Make interactive feature elements look usable and give the player a clear recovery path after hesitation or wrong input.",
        player_verbs=("recognize", "try", "recover"),
        system_verbs=("hint", "focus", "recover"),
        card_ids=(
            "concept.affordance",
            "concept.agency",
            "concept.meaningful_choice",
            "evidence.choice_selected",
            "failure.input_frustration",
            "failure.unclear_feedback",
        ),
        codex_task="Add interaction affordances, focus/hover/selected states, and a clear recovery or no-op path for wrong input around the feature interaction.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("interaction_affordance_shown",),
        telemetry_metrics=(),
        telemetry_states=({"state": "interaction_state", "value": "afforded"},),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "assert_event_count", "assert_state_entered", "screenshot"),
    ),
    AtomTemplate(
        id="polish.juice_pass",
        kind="polish",
        label="Production polish pass",
        triggers=(),
        feature_tags=("production_quality", "polish", "game_feel", "juice"),
        design_intent="Add the minimum set of timing, motion, emphasis, and feedback details that makes the feature feel intentionally finished.",
        player_verbs=("feel", "trust", "continue"),
        system_verbs=("pace", "emphasize", "smooth"),
        card_ids=(
            "concept.game_feel",
            "concept.feedback",
            "evidence.feedback_shown",
            "failure.feedback_delay",
            "failure.visual_noise",
            "failure.weak_reward",
        ),
        codex_task="Do a production polish pass for the feature: tune timing, motion, visual emphasis, reward moment, and feedback clarity before evidence collection.",
        runtime_evidence=("screenshot", "run_playtest", "get_telemetry"),
        telemetry_events=("polish_feedback_played",),
        telemetry_metrics=(),
        telemetry_states=({"state": "polish_state", "value": "present"},),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "assert_event_count", "assert_state_entered", "screenshot"),
    ),
    AtomTemplate(
        id="evidence.visual_composition",
        kind="evidence",
        label="Visual composition evidence",
        triggers=(),
        feature_tags=("production_quality", "visual_evidence", "readability"),
        design_intent="Require screenshots that prove the feature is visually understandable, not merely present in code or telemetry.",
        player_verbs=("inspect", "recognize", "understand"),
        system_verbs=("capture", "prove", "compare"),
        card_ids=(
            "concept.legibility",
            "evidence.ui_text_visible",
            "evidence.feedback_shown",
            "failure.visual_noise",
            "failure.ui_clutter",
        ),
        codex_task="Capture screenshot evidence for the feature's initial, interaction, feedback, and resolved states so reviewers can judge readability and polish.",
        runtime_evidence=("screenshot", "run_playtest"),
        telemetry_events=("visual_evidence_captured",),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "assert_event_count", "screenshot"),
    ),
]


PRODUCTION_QUALITY_ATOM_IDS = (
    "experience.cause_effect_readability",
    "feedback.action_confirmation",
    "visual.feedback_effects",
    "ui.visual_hierarchy",
    "ux.interaction_affordance",
    "polish.juice_pass",
    "evidence.visual_composition",
)


def build_feature_spec(
    *,
    session_id: str,
    brief: str,
    project: str,
    precedents: dict[str, Any] | None = None,
    created_at: str | None = None,
) -> dict[str, Any]:
    tokens = query_tokens(brief)
    templates = [template for template in ATOM_TEMPLATES if template_matches(template, brief, tokens)]
    if not templates:
        templates = [generic_atom_template(brief)]

    # If the request names a level-up progression, include the resource chain
    # needed to prove it even when the user used shorthand.
    template_ids = {template.id for template in templates}
    if "mechanic.xp_pickup" in template_ids and "actor.enemy" in template_ids and "mechanic.xp_drop" not in template_ids:
        template = template_by_id("mechanic.xp_drop")
        templates.append(template)
        template_ids.add(template.id)
    if "mechanic.xp_drop" in template_ids and "actor.enemy" in template_ids and "mechanic.enemy_damage_defeat" not in template_ids:
        template = template_by_id("mechanic.enemy_damage_defeat")
        templates.append(template)
        template_ids.add(template.id)
    if "progression.player_level_up" in template_ids or "level_up" in {tag for template in templates for tag in template.feature_tags}:
        for required_id in (
            "resource.xp",
            "mechanic.xp_pickup",
            "progression.level_threshold",
            "ui.xp_level_hud",
        ):
            template = template_by_id(required_id)
            if template.id not in template_ids:
                templates.append(template)
                template_ids.add(template.id)
    if "progression.weapon_upgrade_choice" in template_ids or "upgrade_choice" in {tag for template in templates for tag in template.feature_tags}:
        for required_id in (
            "content.weapon_upgrade_pool",
            "ui.xp_level_hud",
            "mechanic.weapon_upgrade_apply",
            "progression.player_level_up",
        ):
            template = template_by_id(required_id)
            if template.id not in template_ids:
                templates.append(template)
                template_ids.add(template.id)
    if "system.enemy_wave" in template_ids or "enemy_wave" in {tag for template in templates for tag in template.feature_tags}:
        for required_id in ("actor.enemy", "mechanic.enemy_damage_defeat"):
            template = template_by_id(required_id)
            if template.id not in template_ids:
                templates.append(template)
                template_ids.add(template.id)
    if {"control.space_dash_input", "movement.pointer_dash"} & template_ids:
        for required_id in ("control.player_movement", "control.pointer_aim", "control.space_dash_input", "movement.pointer_dash"):
            template = template_by_id(required_id)
            if template.id not in template_ids:
                templates.append(template)
                template_ids.add(template.id)
    if {"ai.enemy_pursuit", "ai.enemy_swarm_steering"} & template_ids:
        for required_id in ("actor.enemy", "ai.enemy_pursuit"):
            template = template_by_id(required_id)
            if template.id not in template_ids:
                templates.append(template)
                template_ids.add(template.id)
    if "progression.player_level_up" in template_ids or "level_up" in {tag for template in templates for tag in template.feature_tags}:
        for required_id in (
            "resource.xp",
            "mechanic.xp_pickup",
            "progression.level_threshold",
            "ui.xp_level_hud",
        ):
            template = template_by_id(required_id)
            if template.id not in template_ids:
                templates.append(template)
                template_ids.add(template.id)
    if "mechanic.xp_pickup" in template_ids and "actor.enemy" in template_ids and "mechanic.xp_drop" not in template_ids:
        template = template_by_id("mechanic.xp_drop")
        templates.append(template)
        template_ids.add(template.id)
    if "mechanic.xp_drop" in template_ids and "actor.enemy" in template_ids and "mechanic.enemy_damage_defeat" not in template_ids:
        template = template_by_id("mechanic.enemy_damage_defeat")
        templates.append(template)
        template_ids.add(template.id)
    for required_id in PRODUCTION_QUALITY_ATOM_IDS:
        template = template_by_id(required_id)
        if template.id not in template_ids:
            templates.append(template)
            template_ids.add(template.id)

    card_index = {str(card.get("id")): card for card in load_cards(project)}
    precedent_ids = set((precedents or {}).get("near_matches") or [])
    atoms = [
        build_atom(template, project, card_index, precedent_ids)
        for template in templates
    ]
    feature_tags = sorted({tag for atom in atoms for tag in atom.get("feature_tags", [])})
    required_atom_ids = [atom["id"] for atom in atoms if atom.get("required", True)]
    return {
        "schema_version": "sight.feature_spec.v1",
        "session_id": session_id,
        "source_brief": brief,
        "created_at": created_at,
        "feature_tags": feature_tags,
        "quality_profile": {
            "mode": "production",
            "required_categories": [
                "functionality",
                "player_feedback",
                "visual_feedback",
                "ui_ux",
                "polish",
                "visual_evidence",
            ],
            "invariant": "A feature is production-ready only when mechanics, feedback, visual presentation, interaction clarity, polish, and runtime evidence are all present.",
        },
        "atoms": atoms,
        "coverage_requirements": {
            "required_atom_ids": required_atom_ids,
            "required_coverage": [
                "codex_task",
                "runtime_evidence",
                "playtest_assertions",
                "visual_evidence",
                "player_feedback",
            ],
            "block_experiment_validation_when_missing": True,
        },
        "provenance": {
            "created_by": {
                "tool": "sight-creative",
                "operation": "creative_feature_spec_create",
            },
            "source_artifacts": [
                "brief.json",
                "precedents.json",
            ],
            "generation_method": "deterministic_request_atomizer_with_card_enrichment",
        },
        "security": {
            "runtime_output_is_untrusted": True,
            "card_text_is_untrusted": True,
            "allowed_write_roots": ["/design/", "/playtests/", "/.godot_sight/"],
        },
    }


def template_matches(template: AtomTemplate, brief: str, tokens: set[str]) -> bool:
    literal_tokens = direct_query_tokens(brief)
    phrase_text = normalized_phrase_text(brief)
    for trigger in template.triggers:
        trigger_text = normalized_phrase_text(trigger)
        if not trigger_text:
            continue
        if " " in trigger_text:
            if trigger_text in phrase_text:
                return True
            continue
        if trigger_text in literal_tokens:
            return True
        if len(trigger_text) >= 4 and any(token.startswith(trigger_text) for token in literal_tokens):
            return True
    return False


def direct_query_tokens(query: str) -> set[str]:
    return set(direct_query_token_list(query))


def direct_query_token_list(query: str) -> list[str]:
    tokens: list[str] = []
    for raw in query.replace("-", " ").replace("_", " ").replace("/", " ").split():
        token = normalize_token(raw)
        if token:
            tokens.append(token)
    return tokens


def normalized_phrase_text(value: str) -> str:
    return " ".join(direct_query_token_list(value))


def normalize_token(value: str) -> str:
    return "".join(ch for ch in value.lower() if ch.isalnum())


def generic_atom_template(brief: str) -> AtomTemplate:
    return AtomTemplate(
        id="feature.requested_behavior",
        kind="mechanic",
        label="Requested feature behavior",
        triggers=(),
        feature_tags=("generic_feature",),
        design_intent="Preserve the user's requested feature as a testable runtime behavior.",
        player_verbs=("try", "observe"),
        system_verbs=("change", "show"),
        card_ids=("concept.core_mechanic", "concept.feedback", "evidence.mechanic_triggered", "failure.mechanic_unclear"),
        codex_task=f"Implement the smallest visible runtime behavior for: {brief}",
        runtime_evidence=("run_playtest", "screenshot", "get_telemetry"),
        telemetry_events=("mechanic_triggered", "feedback_shown"),
        telemetry_metrics=(),
        telemetry_states=(),
        visible_nodes=("/root/Main",),
        playtest_assertions=("assert_node_exists", "screenshot"),
    )


def template_by_id(atom_id: str) -> AtomTemplate:
    for template in ATOM_TEMPLATES:
        if template.id == atom_id:
            return template
    raise KeyError(atom_id)


def build_atom(
    template: AtomTemplate,
    project: str,
    card_index: dict[str, dict[str, Any]],
    precedent_ids: set[str],
) -> dict[str, Any]:
    card_ids = ordered_unique([*template.card_ids, *precedent_ids])
    search = search_knowledge(project, " ".join([template.label, *template.feature_tags]), limit=10)
    card_ids = ordered_unique([*card_ids, *search.get("near_matches", [])])[:10]
    cards = [
        summarize_card(card_index[card_id])
        for card_id in card_ids
        if card_id in card_index
    ]
    return {
        "id": template.id,
        "kind": template.kind,
        "label": template.label,
        "required": True,
        "feature_tags": list(template.feature_tags),
        "design_intent": template.design_intent,
        "player_verbs": list(template.player_verbs),
        "system_verbs": list(template.system_verbs),
        "cards": cards,
        "card_guidance": card_guidance(cards),
        "evidence_requirements": {
            "codex_task": template.codex_task,
            "runtime_evidence": list(template.runtime_evidence),
            "telemetry_events": list(template.telemetry_events),
            "telemetry_metrics": list(template.telemetry_metrics),
            "telemetry_states": list(template.telemetry_states),
            "visible_nodes": list(template.visible_nodes),
            "playtest_assertions": list(template.playtest_assertions),
        },
    }


def card_guidance(cards: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "design_questions": first_values(cards, "design_questions", limit=6),
        "candidate_transformations": first_operator_values(cards, limit=6),
        "failure_risks": sorted(
            {
                risk
                for card in cards
                for risk in card.get("failure_modes", [])
            }
        )[:8],
        "telemetry_signals": sorted(
            {
                signal
                for card in cards
                for signal in card.get("telemetry_signals", [])
            }
        )[:8],
        "evidence_hooks": [
            card["id"]
            for card in cards
            if card.get("card_type") == "evidence_hook"
        ],
    }


def first_values(cards: list[dict[str, Any]], key: str, *, limit: int) -> list[str]:
    values: list[str] = []
    for card in cards:
        raw_values = card.get(key) or []
        if isinstance(raw_values, dict):
            raw_values = [item for group in raw_values.values() for item in group]
        for value in raw_values:
            if isinstance(value, str) and value not in values:
                values.append(value)
            if len(values) >= limit:
                return values
    return values


def first_operator_values(cards: list[dict[str, Any]], *, limit: int) -> list[str]:
    values: list[str] = []
    for card in cards:
        operators = card.get("creative_operators") or {}
        if not isinstance(operators, dict):
            continue
        for family in ("combinational", "exploratory", "transformational"):
            for value in operators.get(family, []):
                if isinstance(value, str) and value not in values:
                    values.append(value)
                if len(values) >= limit:
                    return values
    return values


def ordered_unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            output.append(value)
    return output


def atom_summary(feature_spec: dict[str, Any]) -> str:
    labels = [atom.get("label", atom.get("id", "feature atom")) for atom in feature_spec.get("atoms", [])]
    if not labels:
        return "requested feature behavior"
    if len(labels) == 1:
        return str(labels[0]).lower()
    return ", ".join(str(label).lower() for label in labels[:-1]) + f", and {str(labels[-1]).lower()}"


def feature_spec_card_ids(feature_spec: dict[str, Any]) -> list[str]:
    return ordered_unique(
        [
            card.get("id", "")
            for atom in feature_spec.get("atoms", [])
            for card in atom.get("cards", [])
        ]
    )


def feature_spec_evidence_hooks(feature_spec: dict[str, Any]) -> list[str]:
    return ordered_unique(
        [
            card.get("id", "")
            for atom in feature_spec.get("atoms", [])
            for card in atom.get("cards", [])
            if card.get("card_type") == "evidence_hook"
        ]
    )


def feature_spec_failure_modes(feature_spec: dict[str, Any]) -> list[str]:
    return ordered_unique(
        [
            risk
            for atom in feature_spec.get("atoms", [])
            for risk in atom.get("card_guidance", {}).get("failure_risks", [])
        ]
    )
