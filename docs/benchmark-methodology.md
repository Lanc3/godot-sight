# Benchmark Methodology

Sight Bench evaluates whether agents produce better creative game-development work with runtime evidence and creative artifacts.

## Benchmark task structure

```yaml
task_id: movement_creativity_001
project: platformer_movement_lab
brief: Improve movement expressiveness without adding more buttons.
constraints:
  max_files_changed: 8
  must_use_existing_input_actions: true
  must_create_playtest: true
  must_record_design_decision: true
expected_artifacts:
  - design/creative_sessions/*/brief.yaml
  - design/creative_sessions/*/candidates.json
  - design/creative_sessions/*/selected-frontier.json
  - design/creative_sessions/*/experiments/*.yaml
  - playtests/creative/*.yml
  - design/creative_sessions/*/evidence/*.json
automatic_grades:
  - project_verifies
  - scene_runs
  - screenshot_exists
  - playtest_passes
  - no_new_runtime_errors
  - changed_player_capability_observed
human_grades:
  - novelty
  - fun_potential
  - legibility
  - fit
  - scope_control
```

## Automatic graders

```text
artifact_completeness
sight_evidence_coverage
runtime_success
novelty_distance
mda_alignment
telemetry_presence
reframe_quality
```

## Human grading export

Export a review bundle with:

- brief
- candidates
- selected frontier
- screenshots
- Playwrite summary
- telemetry summary
- MDA analysis
- final decision

## Rule

Benchmark creativity through evidence quality, diversity, and design-process discipline, not just prose quality.
