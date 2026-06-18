---
name: game-creative-loop
description: Use for creative Godot game development. Create a brief, generate alternatives, compile an experiment, gather Godot Sight evidence, then reframe or record a decision.
argument-hint: "[mechanic | movement | combat | level | ui | onboarding | economy | game-feel]"
user-invocable: true
allowed-tools: Read, Glob, Grep, Shell, CallMcpTool, AskQuestion
---

# Game Creative Loop

Do not implement the first idea.

Do not stop at an MVP-style functional implementation. For every gameplay,
UI, UX, feedback, combat, movement, progression, economy, onboarding, or
game-feel request, the generated `FeatureSpec` must include production-quality
atoms for:

- player feedback and action confirmation;
- cause-and-effect readability;
- visual feedback effects, animation, emphasis, or transition treatment;
- UI hierarchy, readable layout, affordance, and recovery behavior;
- polish, timing, reward moment, and game feel;
- screenshot evidence that proves initial, interaction, feedback, and resolved
  states are visually understandable.

If the implementation proves mechanics but not readability, feedback, visual
presentation, or polish, record `iterate` or `reframe`, not `accepted`.

## Required flow

1. `creative_session_start`
2. `creative_brief_create`
3. `creative_project_dna`
4. `creative_design_space_map`
5. `creative_assumption_mine`
6. `creative_precedent_search`
7. `creative_feature_spec_create`
8. `creative_concept_generate`
9. `creative_concept_evaluate`
10. `creative_frontier_select`
11. `creative_experiment_compile`
12. Implement the compiled Codex handoff.
13. Run Godot Sight evidence.
14. `creative_evidence_analyze`
15. `creative_reframe_suggest` or `creative_decision_record`

## Required artifacts

Every creative change must leave durable artifacts under:

```text
/design/creative_sessions/<session_id>/
```

Required session artifacts:

- `brief.yaml`
- `project-dna.json`
- `design-space.json`
- `assumptions.json`
- `precedents.json`
- `feature-spec.json`
- `candidates.json`
- `evaluation-matrix.csv`
- `selected-frontier.json`
- `experiments/*.yaml`
- `handoffs/*.md`
- `evidence/*.json`
- `mda-analysis.md`
- `final-decision.md` or `reframe-report.md`

## Godot Sight evidence requirement

After implementing an experiment, run:

```text
godot_sight_verify_project
godot_sight_run_scene
godot_sight_get_scene_tree
godot_sight_screenshot
godot_sight_run_playtest, when a playtest exists
godot_sight_get_logs
godot_sight_latest_report
godot_sight_stop
```

Screenshots must prove visual hierarchy, feedback clarity, and polish, not only
that nodes exist.

## Reframing rule

If evidence contradicts the original brief but reveals a better design direction, do not merely tune values. Use `creative_reframe_suggest` and record the new problem statement.
