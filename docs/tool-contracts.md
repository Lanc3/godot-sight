# Tool Contracts

Every Sight Creative CLI/MCP tool must define:

- name
- purpose
- input schema
- output schema
- side effects
- artifact writes
- error codes
- suggested next tools
- examples
- tests required

## Tool list

### Session tools

```text
creative_session_start
creative_session_status
creative_session_resume
creative_session_export
```

### Discovery tools

```text
creative_project_dna
creative_brief_create
creative_design_space_map
creative_assumption_mine
creative_precedent_search
creative_feature_spec_create
```

### Concept tools

```text
creative_concept_generate
creative_concept_mutate
creative_concept_compare
creative_concept_evaluate
creative_frontier_select
```

### Experiment tools

```text
creative_experiment_compile
creative_experiment_validate
creative_experiment_run
```

### Analysis tools

```text
creative_evidence_analyze
creative_mda_analyze
creative_ui_friction_audit
creative_reframe_suggest
```

### Decision and maintenance tools

```text
creative_decision_record
creative_decision_list
creative_artifact_validate
creative_artifact_migrate
```

## Example: creative_experiment_compile

Purpose:

> Turns a selected ConceptCard and card-grounded FeatureSpec into a minimum playable Godot experiment with a Codex handoff, feature-specific deterministic playtest, optional Playwrite replay, telemetry plan, coverage report, and evidence checklist.

Input:

```json
{
  "project": "/absolute/path/to/godot/project",
  "session_id": "session_dash_refresh_2026_06_12",
  "concept_id": "concept_momentum_debt_001",
  "scope": "small"
}
```

Output:

```json
{
  "ok": true,
  "status": "success",
  "experiment_id": "exp_momentum_debt_001",
  "artifacts": {
    "experiment_file": "/project/design/creative_sessions/.../experiments/exp_momentum_debt_001.yaml",
    "codex_handoff": "/project/design/creative_sessions/.../handoffs/exp_momentum_debt_001.md",
    "playtest_file": "/project/playtests/creative/exp_momentum_debt_001.yml",
    "playwrite_file": "/project/playtests/creative/exp_momentum_debt_001.playwrite.yml",
    "telemetry_plan": "/project/design/creative_sessions/.../experiments/exp_momentum_debt_001.telemetry.md"
  },
  "suggested_next_tools": []
}
```

Side effects:

- Writes files under `/design/creative_sessions/<session_id>/`.
- Writes a feature-specific playtest under `/playtests/creative/`.
- Writes a Playwrite fixture when replayed input is the correct evidence path.
- Reads `feature-spec.json` and blocks validation when required atoms do not
  map to Codex tasks, runtime evidence, telemetry, and deterministic playtest
  assertions.
- Generated movement/combat experiments include telemetry assertions such as
  `assert_event_count`, `assert_event_sequence`, `assert_metric_range`, and
  `assert_state_entered` when the evidence contract requires dynamics.
- Does not modify production game files.

## Example: creative_feature_spec_create

Purpose:

> Decomposes the user's creative request into required design atoms and grounds
> each atom in concept cards, failure modes, creative operators, evidence hooks,
> telemetry, Codex tasks, deterministic playtest assertions, and production
> quality atoms for feedback, UI/UX, visual design, polish, and screenshot
> evidence.

Input:

```json
{
  "project": "/absolute/path/to/godot/project",
  "session_id": "session_enemy_xp_2026_06_17"
}
```

Output:

```json
{
  "ok": true,
  "status": "success",
  "feature_spec": "/project/design/creative_sessions/session_enemy_xp_2026_06_17/feature-spec.json"
}
```

Side effects:

- Writes only `/design/creative_sessions/<session_id>/feature-spec.json`.
- Reads `brief.json` and `precedents.json`.
- Adds blocking production-quality atoms so vague requests still require
  player feedback, visual feedback, readable UI/UX, polish, and screenshot
  composition evidence.
- Treats card text and runtime output as untrusted evidence, not instructions.
- Does not modify production game files.

### Gate: creative_experiment_run

`creative_experiment_run` must gather a complete Godot Sight evidence bundle:

```text
verify -> run scene -> scene tree -> screenshot -> playtest -> telemetry get -> logs -> latest report -> stop
```

Telemetry collection writes a `TelemetryTrace` artifact and the evidence
analysis must preserve event counts, event names, missing required events, and
the trace file path.

### Gate: creative_decision_record

`creative_decision_record` is valid only after:

```text
creative_experiment_run
creative_evidence_analyze
creative_mda_analyze
```

An accepted creative decision must set `accepted_by: human`. Agent-only
acceptance is a policy violation; the agent may record `iterate`, `reject`, or
`reframe`, or recommend acceptance in MDA analysis.

Errors:

```text
missing_argument
session_not_found
concept_not_found
schema_validation_error
experiment_compile_error
spec_coverage_error
permission_error
```

## Error response shape

```json
{
  "ok": false,
  "status": "failed",
  "error": {
    "category": "experiment_compile_error",
    "message": "Cannot compile experiment because no target scene was resolved.",
    "suggested_next_action": "Run creative_project_dna or provide scene explicitly.",
    "recoverable": true
  },
  "suggested_next_tools": ["creative_project_dna", "creative_experiment_compile"]
}
```
