# Artifact Paths

## Project-level design files

```text
/design/pillars.md
/design/target-aesthetics.md
/design/player-personas.md
/design/current-core-loop.md
/design/constraints.md
/design/rejected-ideas.md
/design/design-decisions.md
```

## Creative session files

```text
/design/creative_sessions/<session_id>/brief.yaml
/design/creative_sessions/<session_id>/project-dna.json
/design/creative_sessions/<session_id>/design-space.json
/design/creative_sessions/<session_id>/assumptions.json
/design/creative_sessions/<session_id>/precedents.json
/design/creative_sessions/<session_id>/candidates.json
/design/creative_sessions/<session_id>/evaluation-matrix.csv
/design/creative_sessions/<session_id>/selected-frontier.json
/design/creative_sessions/<session_id>/experiments/<experiment_id>.yaml
/design/creative_sessions/<session_id>/handoffs/<experiment_id>.md
/design/creative_sessions/<session_id>/evidence/<experiment_id>.evidence.json
/design/creative_sessions/<session_id>/mda-analysis.md
/design/creative_sessions/<session_id>/reframe-report.md
/design/creative_sessions/<session_id>/final-decision.md
```

## Playtest files

```text
/playtests/creative/<experiment_id>.yml
```

## Runtime evidence files

Godot Sight continues to own:

```text
/.godot_sight/runs/<run_id>/report.md
/.godot_sight/runs/<run_id>/result.json
/.godot_sight/runs/<run_id>/logs.txt
/.godot_sight/runs/<run_id>/screenshots/
```

## Write permissions

By default, Sight Creative may write only:

```text
/design/
/playtests/
/.godot_sight/
```

Writes to production game files must happen through the coding agent's normal edit path, not directly through creative tool calls.
