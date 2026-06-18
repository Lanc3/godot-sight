# Artifact Protocol

Sight Creative is artifact-driven. Every creative operation must produce durable, versioned artifacts.

## Artifact types

```text
CreativeSession
ProjectDNA
DesignBrief
DesignSpace
AssumptionMap
PrecedentHit
FeatureSpec
ConceptCard
EvaluationMatrix
QualityDiversityFrontier
DesignExperiment
CodexHandoff
SightEvidenceBundle
PlaytestResultSummary
PlaywriteSummary
TelemetryTrace
MDAAnalysis
ReframeProposal
DesignDecision
```

## Versioning

Every artifact must include:

```yaml
schema_version: sight.<artifact_type>.v1
created_at: 2026-06-12T00:00:00Z
created_by:
  tool: sight-creative
  version: 0.1.0
```

## Artifact path convention

Project-level design state:

```text
/design/
    pillars.md
    target-aesthetics.md
    player-personas.md
    current-core-loop.md
    constraints.md
    rejected-ideas.md
    design-decisions.md
```

Session state:

```text
/design/creative_sessions/<session_id>/
    brief.yaml
    project-dna.json
    design-space.json
    assumptions.json
    precedents.json
    feature-spec.json
    candidates.json
    evaluation-matrix.csv
    selected-frontier.json
    experiments/
    handoffs/
    evidence/
    mda-analysis.md
    reframe-report.md
    final-decision.md
```

Playtests:

```text
/playtests/creative/<experiment_id>.yml
```

Godot Sight runtime evidence:

```text
/.godot_sight/runs/<run_id>/
```

## Validation rule

Any tool that writes an artifact must validate it before returning success. Invalid artifacts must return `schema_validation_error` and the path to the invalid file.

## Migration rule

When schema versions change, include migrations under:

```text
packages/sight-protocol/migrations/
```

The system must never silently rewrite artifacts without recording the source version, target version, and migration tool version.
