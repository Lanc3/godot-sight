# Sight Creative MCP Server

Thin TypeScript MCP server for Sight Creative.

## Responsibilities

- Expose creative tools to MCP clients.
- Expose resources and prompts.
- Validate arguments.
- Call `sight-creative` CLI.
- Return structured MCP responses.

## Non-responsibilities

- Do not implement creative logic here.
- Do not call Godot directly here.
- Do not manage Godot processes here.

## Tool categories

```text
session
discovery
concept
experiment
analysis
decision
maintenance
```

## Tools

```text
creative_session_start
creative_project_dna
creative_brief_create
creative_design_space_map
creative_assumption_mine
creative_precedent_search
creative_feature_spec_create
creative_concept_generate
creative_concept_evaluate
creative_frontier_select
creative_experiment_compile
creative_experiment_validate
creative_experiment_run
creative_evidence_analyze
creative_mda_analyze
creative_decision_record
```

`creative_feature_spec_create` is the decomposition gate between precedent
search and concept generation. It turns the brief plus concept-card hits into a
card-grounded `feature-spec.json` artifact with required atoms, Codex tasks,
runtime evidence hooks, telemetry requirements, and playtest assertions.

## Resources

```text
sight://schemas/design-brief
sight://schemas/concept-card
sight://schemas/feature-spec
sight://schemas/design-experiment
sight://schemas/design-decision
sight://docs/creative-workflow
sight://docs/artifact-protocol
```

## Development tests

```text
npm test --workspace packages/creative-mcp-server
```
