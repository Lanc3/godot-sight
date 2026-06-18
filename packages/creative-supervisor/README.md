# Sight Creative Supervisor

The creative supervisor is the Python CLI and workflow engine for Sight Creative.

## Responsibilities

- Create and resume creative sessions.
- Write creative artifacts.
- Enforce workflow state transitions.
- Generate concept cards.
- Evaluate and select frontiers.
- Compile experiments.
- Call Godot Sight for runtime evidence.
- Analyze evidence.
- Suggest reframes.
- Record decisions.

## CLI commands

```text
sight-creative session start
sight-creative session status
sight-creative brief create
sight-creative project-dna
sight-creative design-space map
sight-creative assumption mine
sight-creative precedent search
sight-creative feature-spec create
sight-creative concept generate
sight-creative concept evaluate
sight-creative frontier select
sight-creative experiment compile
sight-creative experiment validate
sight-creative decision record
```

Later phases add experiment running, evidence analysis, MDA analysis, reframing,
and artifact migration.

## Rule

The supervisor owns behavior. The MCP server is only an adapter.
