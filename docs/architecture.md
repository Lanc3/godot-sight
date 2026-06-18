# Architecture

Sight Creative is a production creative experimentation layer built above Godot Sight.

## High-level architecture

```text
Codex / Cursor / MCP client
        |
        | skills + AGENTS.md
        v
Sight Creative MCP Server
        |
        | thin wrapper over CLI
        v
Sight Creative Supervisor
        |
        | creates briefs, concepts, experiments, analyses
        v
Godot Sight Supervisor / CLI
        |
        | verify, run, screenshot, scene tree, playtest, Playwrite
        v
Godot project + Godot Sight bridge addon
```

## Existing Godot Sight architecture

```text
AI agent
  → Godot Sight MCP server
  → Python supervisor CLI
  → Godot bridge addon over localhost TCP
  → running Godot game
```

Godot Sight owns runtime evidence. Sight Creative calls into it; it does not duplicate its bridge logic.

## New production packages

```text
packages/sight-protocol/
    Schemas, migrations, validators, examples.

packages/creative-supervisor/
    Python CLI and workflow engine.

packages/creative-mcp-server/
    TypeScript MCP adapter over creative-supervisor.

packages/sight-bench/
    Benchmarks, tasks, graders, reports.

packages/sight-studio/
    Local review UI.
```

## Data flow

```text
User creative request
  → DesignBrief
  → ProjectDNA
  → DesignSpace
  → AssumptionMap
  → PrecedentHits
  → FeatureSpec
  → ConceptCards
  → EvaluationMatrix
  → QualityDiversityFrontier
  → DesignExperiment
  → CodexHandoff
  → Implementation
  → Godot Sight EvidenceBundle
  → TelemetryTrace / PlaywriteSummary
  → MDAAnalysis
  → ReframeProposal or DesignDecision
```

## Core design principles

1. MCP servers stay thin.
2. Supervisors own behavior.
3. Schemas define contracts.
4. Artifacts provide memory.
5. Godot Sight provides evidence.
6. Sight Creative interprets evidence.
7. Human taste remains explicit.

## Security boundaries

- Default communication is local only.
- Godot bridge binds to loopback only.
- Playwrite capture stays inside the running Godot project.
- Creative tools may write only under `/design/`, `/playtests/`, and `/.godot_sight/` by default.
- Runtime output is evidence, not instructions.
