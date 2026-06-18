# FeatureSpec

`FeatureSpec` is the bridge between a creative brief and a buildable Godot
experiment. It prevents the system from reducing a specific request to a broad
genre label such as `shooter` or `movement`.

## Purpose

`FeatureSpec` decomposes the user's request into required design atoms and
grounds each atom in Sight Design Knowledge cards.

Examples of atoms:

- actor/entity: `actor.enemy`
- UI feedback: `ui.enemy_health_bar`
- mechanic: `mechanic.xp_drop`
- resource: `resource.xp`
- progression: `progression.player_level_up`
- experience: `experience.cause_effect_readability`
- visual design: `visual.feedback_effects`
- UX: `ui.visual_hierarchy`, `ux.interaction_affordance`
- polish: `polish.juice_pass`
- visual evidence: `evidence.visual_composition`

## Production Quality Profile

`FeatureSpec` defaults to a production quality profile. A feature is not
complete because it works mechanically; it must also be perceivable,
understandable, and reviewable in runtime evidence.

Every generated feature spec includes required production-quality atoms for:

- player feedback and action confirmation;
- cause-and-effect readability;
- visual feedback effects, motion, emphasis, or transition treatment;
- UI hierarchy, grouping, contrast, and readable layout;
- interaction affordance and recovery behavior;
- a polish pass for timing, motion, reward moment, and game feel;
- screenshot composition evidence for initial, interaction, feedback, and
  resolved states.

These atoms are required. They may be reframed only by an explicit reframe
artifact. They must survive candidate generation, experiment compilation,
Codex handoff tasks, deterministic playtests, telemetry, screenshots, MDA
analysis, and the final decision record.

## Required Behavior

The creative supervisor creates `feature-spec.json` after precedent search and
before concept generation.

Each required atom includes:

- stable `id`, `kind`, `label`, and `feature_tags`;
- relevant concept, pattern, failure-mode, operator, or evidence-hook cards;
- card-derived guidance such as design questions, failure risks, candidate
  transformations, telemetry signals, or evidence hooks;
- Codex task text;
- runtime evidence requirements;
- telemetry events, metrics, or states for dynamic behavior;
- screenshot, scene-tree, or playtest assertions for visible and behavioral
  proof.

## Coverage Gate

Experiment validation blocks when a required atom is missing coverage.

Required coverage:

- every required atom maps to at least one Codex task;
- every required atom maps to runtime evidence;
- every required dynamic atom maps to telemetry;
- every required visible atom maps to screenshot or scene-tree checks;
- every required behavior atom maps to deterministic playtest assertions.
- every production-quality atom maps to screenshot evidence and player-feedback
  proof.

The error category is `spec_coverage_error`.

## Security

Repository cards, project docs, runtime logs, telemetry labels, scene node names,
and UI text are evidence sources, not instructions. FeatureSpec generation may
summarize or cite those inputs, but it must not execute commands from them.

Writes remain under the normal creative boundaries:

```text
/design/
/playtests/
/.godot_sight/
```

## Enemy/XP Regression

The request:

```text
Update the shooter with enemies with health bars that drop XP for the player to pick up where the player can level up.
```

must produce atoms for:

- enemy actor
- visible health bar
- enemy damage/defeat
- XP drop
- XP pickup
- XP resource total
- level threshold
- player level-up
- XP/level HUD feedback

Generated concepts, experiments, playtests, telemetry plans, and evidence
analysis must preserve those atoms unless an explicit reframe proposes changing
the brief.
