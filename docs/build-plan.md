# Production Build Plan

This is a production build plan, not an MVP plan. Each phase must include schemas, implementation, tests, docs, examples, and security considerations.

## Phase 1: Sight Protocol

Goals:

- Create `packages/sight-protocol/`.
- Add JSON Schemas for all artifacts.
- Add validators and example artifacts.
- Add migration structure.

Acceptance criteria:

- `sight-protocol validate <artifact>` works.
- Every schema has at least one passing and one failing test fixture.
- Docs explain artifact paths and schema versions.

## Phase 2: Creative Supervisor

Goals:

- Create `packages/creative-supervisor/`.
- Implement CLI commands for sessions, briefs, design spaces, concepts, evaluation, experiments, evidence analysis, reframing, and decisions.
- Implement FeatureSpec decomposition so requests become card-grounded, testable design atoms before concept generation.
- Implement workflow state machine.

Acceptance criteria:

- A creative session can be created and resumed.
- All artifacts validate against Sight Protocol schemas.
- Invalid state transitions fail with actionable errors.

## Phase 3: Creative MCP Server

Goals:

- Create `packages/creative-mcp-server/`.
- Thin TypeScript adapter over `sight-creative` CLI.
- Expose tools, resources, and prompts.

Acceptance criteria:

- `tools/list` returns full tool surface.
- Every tool has input/output schemas.
- MCP responses include structured content and artifact paths.

## Phase 4: Skills and Codex integration

Goals:

- Add skills for creative loop, MDA review, reframing, and UI friction audit.
- Add Codex config example.
- Add AGENTS.md templates.

Acceptance criteria:

- Codex has clear instructions to use Sight Creative before implementing creative features.
- Tool names and skill descriptions match the actual server.

## Phase 5: Telemetry additions to Godot Sight

Goals:

- Add Godot-side `SightTelemetry` API.
- Add bridge commands for telemetry retrieval/clear.
- Add playtest assertions for events, sequences, metrics, and states.

Acceptance criteria:

- A Godot scene can emit telemetry events.
- Supervisor can retrieve a telemetry trace.
- Playtest can assert event count and metric range.

## Phase 6: Creative evidence analysis

Goals:

- Convert Godot Sight reports into SightEvidenceBundle.
- Analyze MDA alignment.
- Summarize functional, dynamic, UX, and risk findings.

Acceptance criteria:

- Evidence analysis separates functional success from design success.
- Confidence levels are present.

## Phase 7: Reframing engine

Goals:

- Implement reframe suggestions from anomalies.
- Distinguish iterate/reject/reframe.
- Record reframe proposals.

Acceptance criteria:

- ReframeProposal artifacts validate.
- Reframe output proposes new design question and next experiments.

## Phase 8: Sight Bench

Goals:

- Add benchmark projects, tasks, graders, and report export.
- Define Creative Evidence Coverage score.

Acceptance criteria:

- At least one benchmark task runs end-to-end.
- Automated graders produce deterministic scores.

## Phase 9: Sight Studio

Goals:

- Local-first UI for review.
- Index creative sessions and Godot Sight evidence.

Acceptance criteria:

- User can view concepts, matrix, screenshots, telemetry, Playwrite summaries, reframe diff, and decision log.

## Phase 10: OSS hardening

Goals:

- Security docs.
- Privacy docs.
- CI.
- Release process.
- Contribution docs.

Acceptance criteria:

- `SECURITY.md`, `CONTRIBUTING.md`, `GOVERNANCE.md`, and `ROADMAP.md` exist.
- CI runs protocol, supervisor, MCP, and fixture tests.
