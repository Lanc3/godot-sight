# Creative Workflow State Machine

The creative supervisor must be resumable and stateful. Do not let agents skip required phases.

## States

```text
created
briefed
project_dna_loaded
design_space_mapped
assumptions_mined
precedents_loaded
candidates_generated
candidates_evaluated
frontier_selected
experiments_compiled
implementation_ready
sight_evidence_collected
evidence_analyzed
mda_analyzed
reframe_suggested
decision_recorded
archived
```

The supervisor must not allow `creative_decision_record` before
`creative_experiment_run`, `creative_evidence_analyze`, and
`creative_mda_analyze` have succeeded. Accepted decisions require an explicit
human gate; an agent may recommend acceptance but must record `iterate` until a
human approves taste and fit.

## Transition rule

Each transition must produce or update an artifact. A tool may be blocked if prerequisites are missing.

Example blocked response:

```json
{
  "ok": false,
  "status": "blocked",
  "error": {
    "category": "invalid_workflow_state",
    "message": "Cannot run experiment before an experiment has been compiled.",
    "suggested_next_action": "Call creative_experiment_compile."
  },
  "state": "frontier_selected",
  "next_allowed_tools": ["creative_experiment_compile"]
}
```

## Resume behavior

`creative_session_resume` must:

- read the session manifest
- validate artifacts
- determine current state
- list next allowed tools
- list missing/invalid artifacts

## Session manifest

```json
{
  "schema_version": "sight.creative_session.v1",
  "session_id": "session_dash_refresh_2026_06_12",
  "state": "frontier_selected",
  "project": "/absolute/path/to/project",
  "artifacts": {},
  "next_allowed_tools": ["creative_experiment_compile"]
}
```
