# Schema Index

Canonical schemas live in:

```text
packages/sight-protocol/schemas/
```

Required schemas:

```text
creative-session.schema.json
project-dna.schema.json
design-brief.schema.json
design-space.schema.json
assumption-map.schema.json
precedent-hit.schema.json
feature-spec.schema.json
concept-card.schema.json
evaluation-matrix.schema.json
frontier.schema.json
design-experiment.schema.json
codex-handoff.schema.json
sight-evidence-bundle.schema.json
playtest-result-summary.schema.json
playwrite-summary.schema.json
telemetry-trace.schema.json
mda-analysis.schema.json
reframe-proposal.schema.json
design-decision.schema.json
```

Every schema must have:

- `$schema`
- `$id`
- `title`
- `type`
- `required`
- `additionalProperties` policy
- examples under `packages/sight-protocol/examples/`
- fixtures under `packages/sight-protocol/tests/fixtures/`
