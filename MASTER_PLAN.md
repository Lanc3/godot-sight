Godot Sight should stay as the existing runtime evidence layer: it already lets agents verify, run, inspect, screenshot, interact with, playtest, capture/replay Playwrites, and read structured reports from a running Godot project. The repo already has the right separation: MCP client → thin MCP server → Python supervisor → Godot bridge addon. It also already exposes 16 MCP tools, including Playwrite capture/replay/promote and latest reports.

The upgrade path is therefore:

```
Godot Sight
    existing runtime evidence system

+ Sight Protocol
    schemas and durable artifact contracts

+ Sight Design Knowledge
    concept repository / game-design ontology

+ Sight Creative
    creative workflow supervisor + MCP server

+ Telemetry
    runtime dynamics evidence

+ Sight Bench
    benchmark and grading suite

+ Sight Studio
    local review UI

+ OSS hardening
    security, docs, release, contribution process
```

## Production upgrade checklist

## Status correction after factory audit

Earlier checklist ticks through Phase 8 represented scaffold availability:
packages, schemas, command names, artifacts, and skill files existed. They did
not prove the intended creative feature factory. The production acceptance bar is
the final end-to-end checklist at the bottom of this file.

As of the runtime-factory correction, Sight Creative now enforces:

- no `creative_decision_record` before Godot Sight evidence collection,
  evidence analysis, and MDA analysis;
- feature-specific Playwrite-backed playtest compilation for twin-stick style
  movement/combat controls;
- `creative_experiment_run` orchestration through Godot Sight verify/run/scene
  tree/screenshot/playtest/log/report/stop;
- schema-backed evidence bundle, MDA analysis, and decision artifacts;
- rejection of `accepted` decisions unless explicit `accepted_by=human` is
  supplied.

Remaining unchecked items are still real product gaps, especially human
Playwrite analysis, Sight Bench, Studio, and full security hardening.

Factory audit gap:

- the 200-card design repository was searched, but retrieved cards were mostly
  copied into `knowledge_refs` instead of shaping the generated design;
- feature requests were compressed into one broad `feature_kind`, which allowed
  required mechanics such as enemies, health bars, XP drops, pickup, and
  level-up to disappear from generated concepts and playtests;
- the next production feature is a card-grounded `FeatureSpec` pipeline that
  decomposes requests into required design atoms and blocks compilation unless
  those atoms survive into concepts, experiments, Codex tasks, telemetry, and
  deterministic playtests.

### Phase 0 — Prepare the repo

- [x] Create a new branch: `sight-creative-production`.
- [x] Add `CODEX_HANDOFF.md`.
- [x] Add/upgrade root `AGENTS.md`.
- [x] Add `.codex/config.toml.example`.
- [x] Import the Codex handoff docs zip.
- [x] Import the game-design concept repository seed zip.
- [x] Fix current documentation drift: README says 16 MCP tools; older skill text may still mention 12.
- [x] Run the current test suite before adding anything.

**Inputs already created:**

- Codex handoff zip
- Game-design concept repository seed

**Done when:**

- [x] Existing Godot Sight tests still pass.
- [x] Codex can read `CODEX_HANDOFF.md`.
- [x] Repository clearly says this is a production upgrade, not an MVP.

### Phase 1 — Lock down the existing Godot Sight base

Do this before adding creativity.

- [x] Confirm current `packages/supervisor/` tests pass.
- [x] Confirm current `packages/mcp-server/` tests pass.
- [x] Confirm one example project can run:
    - [x] doctor
    - [x] project-info
    - [x] verify
    - [x] run-scene
    - [x] scene-tree
    - [x] screenshot
    - [x] stop
- [x] Confirm playtest YAML still runs.
- [x] Confirm Playwrite capture/replay/promote still works.
- [x] Add a baseline CI job for the current repo.
- [x] Add a `docs/current-runtime-baseline.md`.

Godot Sight's current skill loop is already the right runtime pattern: EDIT → VERIFY → RUN → SEE → ASSERT → STOP. Keep this loop intact.

**Done when:**

- [x] The existing runtime evidence layer is green and unchanged in behavior.
- [x] New creative work has not polluted the existing Godot Sight runtime layer.

### Phase 2 — Add sight-protocol

Create the public schema layer first.

- [x] Create `packages/sight-protocol/`.
- [x] Add JSON schemas for:
    - [x] CreativeSession
    - [x] ProjectDNA
    - [x] DesignBrief
    - [x] DesignSpace
    - [x] AssumptionMap
    - [x] PrecedentHit
    - [x] ConceptCard
    - [x] EvaluationMatrix
    - [x] QualityDiversityFrontier
    - [x] DesignExperiment
    - [x] CodexHandoff
    - [x] SightEvidenceBundle
    - [x] TelemetryTrace
    - [x] MDAAnalysis
    - [x] ReframeProposal
    - [x] DesignDecision
- [x] Add example artifacts for every schema.
- [x] Add schema validator CLI.
- [x] Add schema migration structure.
- [x] Add tests for valid and invalid artifacts.
- [x] Add docs:
    - [x] `docs/artifact-protocol.md`
    - [x] `docs/schema-index.md`
    - [x] `docs/artifact-paths.md`

**Rule:**

No creative MCP tools before artifact schemas exist.

**Done when:**

- [x] `sight-protocol validate examples/` passes.
- [x] Every durable artifact has a schema.
- [x] Every schema has at least one valid and one invalid test fixture.

### Phase 3 — Add the game-design concept repository

Import and wire the 200-card seed repository.

- [x] Create `design-reference/concept-repository/`.
- [x] Add:
    - [x] 40 concept cards
    - [x] 50 pattern/mechanic cards
    - [x] 50 failure-mode cards
    - [x] 30 creative-operator cards
    - [x] 30 evidence-hook cards
- [x] Add source registry.
- [x] Add card schemas.
- [x] Add concept repository validator.
- [x] Add `index.json`.
- [x] Add docs:
    - [x] `docs/precedent-library.md`
    - [x] `docs/concept-repository.md`
    - [x] `docs/concept-card-contract.md`
- [x] Add tests:
    - [x] all cards validate
    - [x] IDs are unique
    - [x] source refs exist
    - [x] every card has evidence hooks
    - [x] every card has failure modes where applicable

**Purpose:**

This is the agent's game-design vocabulary.

It should support:

- design-space mapping
- assumption mining
- novelty comparison
- failure-mode detection
- creative operators
- experiment compilation
- evidence planning

**Done when:**

- [x] Concept repository validates.
- [x] Codex can search concepts by ID/category/tag.
- [x] Every concept connects to Godot Sight evidence requirements.

### Phase 4 — Add creative-supervisor

This is the main creative workflow engine.

- [x] Create `packages/creative-supervisor/`.
- [x] Follow existing Godot Sight pattern:
    - [x] Python CLI owns real work.
    - [x] MCP server later stays thin.
- [x] Add commands:
    - [x] `sight-creative session start`
    - [x] `sight-creative session status`
    - [x] `sight-creative project-dna`
    - [x] `sight-creative brief create`
    - [x] `sight-creative design-space map`
    - [x] `sight-creative assumption mine`
    - [x] `sight-creative precedent search`
    - [x] `sight-creative concept generate`
    - [x] `sight-creative concept evaluate`
    - [x] `sight-creative frontier select`
    - [x] `sight-creative experiment compile`
    - [x] `sight-creative experiment validate`
    - [x] `sight-creative decision record`
- [x] Add workflow state machine.
- [x] Add artifact read/write layer.
- [x] Add structured errors.
- [x] Add tests for every command.

**State machine:**

```
created
→ briefed
→ project_dna_loaded
→ design_space_mapped
→ assumptions_mined
→ precedents_loaded
→ candidates_generated
→ candidates_evaluated
→ frontier_selected
→ experiments_compiled
→ implementation_ready
→ evidence_collected
→ evidence_analyzed
→ reframe_or_decision_recorded
```

**Done when:**

- [x] A complete creative session can be generated without touching Godot code.
- [x] It writes durable artifacts under `/design/creative_sessions/<session_id>/`.
- [x] It can resume after interruption.
- [x] It blocks invalid workflow jumps.

### Phase 5 — Add concept generation and evaluation

Build the actual creative reasoning modules.

- [x] Implement combinational generation.
- [x] Implement exploratory generation.
- [x] Implement transformational generation.
- [x] Implement assumption inversion.
- [x] Implement constraint injection.
- [x] Implement mechanic transfer.
- [x] Implement failure-mode repurposing.
- [x] Implement concept evaluation:
    - [x] novelty
    - [x] player value
    - [x] coherence
    - [x] surprise
    - [x] feasibility
    - [x] generativity
    - [x] learnability
    - [x] production cost
    - [x] project fit
    - [x] risk
    - [x] evidence strength
    - [x] confidence
- [x] Implement quality-diversity frontier selection.

**Important rule:**

Do not pick only the highest average score.
Select a frontier:

- safe/high-value
- high-novelty
- transformational
- low-cost prototype
- high-legibility
- high-generativity

**Done when:**

- [x] Given a brief, the system generates concept cards.
- [x] Concepts are separated into combinational, exploratory, and transformational types.
- [x] Concepts are scored with confidence.
- [x] A diverse frontier is selected.

### Phase 5A -- Add FeatureSpec and card-grounded atom reasoning

This is the missing production feature found by the enemy/XP factory audit.
The concept repository must become active design knowledge, not reference
decoration.

- [x] Add `FeatureSpec` schema to Sight Protocol.
- [x] Add valid and invalid `FeatureSpec` fixtures.
- [x] Add example artifact for the enemy health/XP/level-up request.
- [x] Add `creative_feature_spec_create` or equivalent supervisor operation.
- [x] Insert the operation into the workflow after brief/project DNA and before
      concept generation.
- [x] Decompose each creative request into required design atoms:
    - [x] actors/entities
    - [x] player verbs
    - [x] system verbs
    - [x] resources
    - [x] UI/feedback obligations
    - [x] progression/state changes
    - [x] success conditions
    - [x] failure/risk conditions
    - [x] evidence obligations
- [x] For each atom, retrieve and attach relevant repository cards:
    - [x] concepts
    - [x] patterns
    - [x] failure modes
    - [x] creative operators
    - [x] evidence hooks
- [x] Promote card guidance into structured atom enrichments:
    - [x] design questions
    - [x] candidate transformations
    - [x] failure risks
    - [x] telemetry signals
    - [x] playtest assertions
    - [x] screenshot/scene-tree evidence hooks
- [x] Preserve user-required atoms as non-optional constraints unless a reframe
      artifact explicitly proposes changing the request.
- [x] Add composable feature tags instead of one scalar `feature_kind`, for
      example:
    - [x] `combat_target`
    - [x] `health_bar`
    - [x] `loot_drop`
    - [x] `pickup_resource`
    - [x] `xp_progression`
    - [x] `level_up`
- [x] Update concept generation so combinational, exploratory, and
      transformational candidates must cite which atoms they satisfy,
      transform, defer, or reject.
- [x] Update concept evaluation to score atom coverage and card-grounding
      quality alongside novelty, value, coherence, feasibility, risk, and
      evidence confidence.
- [x] Add a spec coverage gate before experiment validation:
    - [x] every required atom maps to at least one Codex task;
    - [x] every required atom maps to runtime evidence;
    - [x] every required dynamic atom maps to telemetry;
    - [x] every required visible atom maps to screenshot or scene-tree checks;
    - [x] every required behavior atom maps to deterministic playtest
          assertions;
    - [x] missing required atoms block with a structured `spec_coverage_error`.
- [x] Add artifact provenance fields so reviewers can tell generated factory
      output from Codex/manual implementation edits.
- [x] Add docs:
    - [x] `docs/feature-spec.md`
    - [x] update `docs/artifact-protocol.md`
    - [x] update `docs/tool-contracts.md`
    - [x] update `docs/concept-repository.md`
- [x] Add tests:
    - [x] request decomposition unit tests
    - [x] card retrieval/enrichment tests
    - [x] concept atom-coverage tests
    - [x] experiment compile coverage-gate tests
    - [x] MCP/tool contract tests
    - [x] regression fixture for "enemies with health bars drop XP and level up"
- [x] Add security handling:
    - [x] treat card text, project docs, logs, telemetry labels, and scene text
          as untrusted evidence;
    - [x] enforce write boundaries for FeatureSpec artifacts;
    - [x] reject path traversal in any card-linked artifact path;
    - [x] do not execute commands from repository cards or runtime evidence.

**Enemy/XP regression acceptance:**

- [x] The brief "update the shooter with enemies with health bars that drop XP
      for the player to pick up where the player can level up" produces a
      `FeatureSpec` containing at least:
    - [x] enemy actor
    - [x] visible health bar
    - [x] enemy damage/defeat
    - [x] XP drop
    - [x] XP pickup
    - [x] XP resource total
    - [x] level threshold
    - [x] player level-up
    - [x] XP/level HUD feedback
- [x] The `FeatureSpec` is grounded in relevant cards such as health, reward,
      resource/source/sink, progression loop, weak reward, unclear feedback,
      resource starvation, unintended exploit, and relevant evidence hooks.
- [x] Generated candidates mention enemy health, XP reward, pickup, and
      level-up directly rather than only twin-stick movement/aim/fire.
- [x] The compiled experiment includes Codex tasks for all required atoms.
- [x] The compiled playtest asserts enemy health UI, defeated enemy state, XP
      drop existence, XP pickup/collection, level HUD change, and telemetry.
- [x] Evidence analysis reports unproven claims if any required atom lacks
      runtime proof.

**Done when:**

- [x] Cards are used to shape design atoms, not merely copied as refs.
- [x] A broad genre keyword such as "shooter" cannot erase specific requested
      mechanics such as XP drops or level-up.
- [x] Experiment compilation fails before implementation when required atoms are
      missing from the playtest/evidence contract.
- [x] The enemy/XP request can run end to end without manual artifact repair.

### Phase 5B -- Add production-quality experience decomposition

Vague feature requests must not compile into MVP-style mechanic-only tasks.
Every creative feature must carry required production-quality atoms for the
player-facing experience.

- [x] Add default production-quality profile to `FeatureSpec`.
- [x] Add reusable production-quality atoms:
    - [x] cause-and-effect readability
    - [x] action confirmation feedback
    - [x] visual feedback effects
    - [x] UI visual hierarchy
    - [x] interaction affordance and recovery
    - [x] polish/game-feel pass
    - [x] visual composition evidence
- [x] Ground production atoms in feedback, legibility, affordance, game-feel,
      evidence, and failure-mode cards.
- [x] Compile production atoms into Codex tasks, telemetry events, states,
      screenshots, and deterministic playtest assertions.
- [x] Add a `visual_evidence_contract` to compiled experiments.
- [x] Block coverage if production atoms omit screenshot evidence.
- [x] Update protocol schema for production atom kinds.
- [x] Update docs and user-invoked creative-loop skills.
- [x] Add a vague-request regression proving production atoms are created.

**Done when:**

- [x] A vague request such as "make the dash feel better" generates required
      feedback, UI/UX, visual, polish, and screenshot-evidence atoms.
- [x] Generated handoffs warn that production quality is blocking, not cleanup.
- [x] Generated playtests assert production feedback telemetry and screenshots.

### Phase 6 — Add experiment compilation

This is the key bridge from "idea" to "Codex can build it."

- [x] Implement `creative_experiment_compile`.
- [x] Compile from `FeatureSpec` atoms and selected ConceptCards instead of a
      single broad `feature_kind`.
- [x] Generate feature-specific playtests from atom evidence requirements.
- [x] Include a spec coverage report in the DesignExperiment artifact.
- [x] Convert a selected ConceptCard into:
    - [x] DesignExperiment YAML
    - [x] Codex handoff markdown
    - [x] Godot scene/test plan
    - [x] Playtest YAML skeleton
    - [x] telemetry plan
    - [x] evidence checklist
    - [x] success criteria
    - [x] failure criteria
    - [x] reframe triggers
- [x] Write artifacts under:
    - [x] `/design/creative_sessions/<session_id>/experiments/`
    - [x] `/design/creative_sessions/<session_id>/handoffs/`
    - [x] `/playtests/creative/`

**Example output expectation:**

```
/design/creative_sessions/2026-.../experiments/exp_momentum_debt_001.yaml
/design/creative_sessions/2026-.../handoffs/exp_momentum_debt_001.codex.md
/playtests/creative/exp_momentum_debt_001.yml
```

**Done when:**

- [x] Codex can read one generated handoff and implement the experiment.
- [x] Every experiment has testable evidence requirements.
- [x] Every experiment states what would cause iteration, rejection, or reframing.
- [x] Every experiment proves all non-deferred `FeatureSpec` atoms or blocks
      before implementation.

### Phase 7 — Add creative-mcp-server

Now expose the creative supervisor to Codex/Cursor through MCP.

- [x] Create `packages/creative-mcp-server/`.
- [x] Keep it thin like the current Godot Sight MCP server.
- [x] Expose tools:
    - [x] creative_session_start
    - [x] creative_session_status
    - [x] creative_project_dna
    - [x] creative_brief_create
    - [x] creative_design_space_map
    - [x] creative_assumption_mine
    - [x] creative_precedent_search
    - [x] creative_feature_spec_create
    - [x] creative_concept_generate
    - [x] creative_concept_evaluate
    - [x] creative_frontier_select
    - [x] creative_experiment_compile
    - [x] creative_experiment_validate
    - [x] creative_experiment_run
    - [x] creative_evidence_analyze
    - [x] creative_mda_analyze
    - [x] creative_reframe_suggest
    - [x] creative_decision_record
- [x] Expose MCP resources:
    - [x] sight://project/dna
    - [x] sight://session/current
    - [x] sight://session/{id}/concepts
    - [x] sight://session/{id}/experiments
    - [x] sight://schemas/concept-card
    - [x] sight://schemas/feature-spec
    - [x] sight://patterns/mechanics
    - [x] sight://failure-modes/*
- [x] Expose prompts:
    - [x] sight-create-brief
    - [x] sight-generate-mechanic-frontier
    - [x] sight-compile-experiment
    - [x] sight-review-evidence
    - [x] sight-reframe-design

**Done when:**

- [x] Codex can call the creative MCP server.
- [x] The creative MCP server delegates to the Python creative supervisor.
- [x] It returns structured output and artifact paths.
- [x] Tool errors include suggested next tools.

### Phase 8 — Add Codex/Cursor skills

The tools are not enough. Agents need workflow pressure.

- [x] Add `skills/game-creative-loop/SKILL.md`.
- [x] Add `skills/mda-evidence-review/SKILL.md`.
- [x] Add `skills/reframe-design/SKILL.md`.
- [x] Add `skills/game-ui-friction-audit/SKILL.md`.
- [x] Add `skills/playwrite-creative-loop/SKILL.md`.
- [x] Add Codex setup docs.
- [x] Add Cursor setup docs.
- [x] Add project templates:
    - [x] `templates/AGENTS.md`
    - [x] `templates/.codex/config.toml`
    - [x] `templates/.cursor/mcp.json`

**Skill trigger rule:**

Use the creative loop for:

- mechanics
- movement
- combat
- UI
- onboarding
- levels
- economy
- progression
- game feel
- player experience

**Done when:**

- [x] Codex no longer jumps straight to implementation on creative tasks.
- [x] The skill forces brief -> FeatureSpec -> concepts -> experiment ->
      evidence -> decision.

### Phase 9 — Add telemetry to Godot Sight

This is the biggest runtime upgrade.

Godot Sight already sees scene trees, screenshots, input, playtests, logs, and reports. Telemetry adds gameplay dynamics evidence.

- [x] Add Godot-side telemetry singleton/addon API:
    - [x] `GodotSightBridge.event(name, payload)` / `SightTelemetry.event(name, payload)` when autoloaded under that name
    - [x] `GodotSightBridge.metric(name, value)` / `SightTelemetry.metric(name, value)` when autoloaded under that name
    - [x] `GodotSightBridge.state(name, value)` / `SightTelemetry.state(name, value)` when autoloaded under that name
- [x] Add bridge support:
    - [x] get telemetry
    - [x] clear telemetry
    - [x] export trace
- [x] Add supervisor commands:
    - [x] godot-sight telemetry get
    - [x] godot-sight telemetry clear
    - [x] godot-sight telemetry export
- [x] Add MCP tools:
    - [x] godot_sight_get_telemetry
    - [x] godot_sight_clear_telemetry
    - [x] godot_sight_export_telemetry
- [x] Add playtest assertions:
    - [x] assert_event_count
    - [x] assert_event_sequence
    - [x] assert_metric_range
    - [x] assert_state_entered
- [x] Add tests in:
    - [x] supervisor
    - [x] MCP server
    - [x] example Godot project

**Example telemetry:**

```gdscript
SightTelemetry.event("dash_started", {
    "actor": "player",
    "position": global_position,
    "debt_before": debt_before,
    "debt_after": debt_after
})
```

**Done when:**

- [x] A running Godot scene can emit telemetry.
- [x] Godot Sight can retrieve telemetry.
- [x] Playtests can assert telemetry events.
- [x] Creative evidence analysis can consume telemetry traces.

### Phase 10 — Add experiment running and evidence analysis

Now connect Sight Creative back to Godot Sight.

- [x] Implement `creative_experiment_run`.
- [ ] It should call Godot Sight:
    - [x] verify
    - [x] run scene
    - [x] wait for scene
    - [x] scene tree
    - [x] screenshot
    - [x] run playtest
    - [x] get telemetry
    - [x] get logs
    - [x] latest report
    - [x] stop
- [x] Implement `creative_evidence_analyze`.
- [x] Implement `creative_mda_analyze`.
- [ ] Write:
    - [x] SightEvidenceBundle
    - [x] TelemetryTrace
    - [x] MDAAnalysis
    - [x] evidence summary markdown

**Analysis should separate:**

functional evidence:

- Did the project run?
- Did the scene load?
- Did the mechanic trigger?

dynamics evidence:

- Did behavior change?
- Did enemy/player/system state change?

aesthetic proxy:

- Is there evidence for speed, tension, mastery, confusion, etc.?

confidence:

- predicted only
- runtime verified
- telemetry verified
- human Playwrite verified

**Done when:**

- [x] The system can run a compiled experiment through Godot Sight.
- [x] It produces an evidence bundle.
- [x] It can say what was proven, what was not proven, and what needs human play.

### Phase 11 — Add reframing

This is what makes the system genuinely creative.

- [x] Implement `creative_reframe_suggest`.
- [ ] Inputs:
    - [x] original brief
    - [x] concept
    - [x] experiment
    - [x] evidence bundle
    - [x] telemetry
    - [ ] Playwrite summary
    - [ ] human notes
- [ ] Outputs:
    - [x] ReframeProposal
    - [x] old frame
    - [x] observed anomaly
    - [x] failed assumption
    - [x] new frame
    - [x] new design question
    - [x] next experiments
- [x] Add `creative_decision_record`.

**Decision outcomes:**

- accepted
- rejected
- iterate
- reframe
- park_for_later

**Done when:**

- [ ] The system can distinguish "tune it" from "the design question changed."
- [ ] Every creative session ends with a recorded decision.

### Phase 12 — Integrate Playwrite into creative work

The human taste loop should use your existing Playwrite system.

- [ ] Add creative Playwrite workflow docs.
- [ ] Add Playwrite summary artifact.
- [ ] Add post-play human observation schema.
- [ ] Add Playwrite replay result parser.
- [ ] Add promotion-to-regression flow.
- [ ] Connect Playwrite evidence to:
    - [ ] MDAAnalysis
    - [ ] ReframeProposal
    - [ ] DesignDecision

Current Playwrite already supports capture, replay, promotion, and wrapper playtests. Use it as the human behavior bridge.

**Done when:**

- [ ] A human can play a creative experiment.
- [ ] The trace can be replayed.
- [ ] It can be promoted into durable evidence.
- [ ] The creative analyzer can use the trace.

### Phase 13 — Add Sight Bench

Benchmarking is how you prove this works.

- [ ] Create `packages/sight-bench/`.
- [ ] Add benchmark task schema.
- [ ] Add benchmark projects:
    - [ ] movement lab
    - [ ] combat lab
    - [ ] stealth/information lab
    - [ ] UI/onboarding lab
    - [ ] economy/balance lab
    - [ ] puzzle/rule lab
- [ ] Add graders:
    - [ ] artifact completeness
    - [ ] creative evidence coverage
    - [ ] runtime success
    - [ ] playtest success
    - [ ] telemetry coverage
    - [ ] design-decision coverage
- [ ] Add human grading export format.
- [ ] Add reports.

**Core metric:**

Creative Evidence Coverage =

    brief exists
  + assumptions exist
  + candidate diversity exists
  + novelty comparison exists
  + selected frontier exists
  + experiment exists
  + implementation handoff exists
  + runtime evidence exists
  + telemetry exists
  + playtest or Playwrite exists
  + MDA analysis exists
  + decision exists

**Done when:**

- [ ] You can run a benchmark task against an agent.
- [ ] It produces a score/report.
- [ ] It measures evidence quality, not vague "creativity."

### Phase 14 — Add Sight Studio

This can come after the CLI/MCP path works.

- [ ] Create `packages/sight-studio/`.
- [ ] Local-only UI.
- [ ] Read-only first.
- [ ] Display:
    - [ ] creative sessions
    - [ ] concept cards
    - [ ] evaluation matrix
    - [ ] frontier
    - [ ] experiments
    - [ ] screenshots
    - [ ] telemetry trace
    - [ ] Playwrite summaries
    - [ ] MDA analysis
    - [ ] reframe proposals
    - [ ] decision log
- [ ] Add export bundle button.

**Done when:**

- [ ] A human can inspect the creative process without reading raw JSON/YAML.
- [ ] Evidence and decisions are reviewable.

### Phase 15 — Security and privacy hardening

Do this before public release.

- [ ] Add/upgrade `SECURITY.md`.
- [ ] Add `docs/security-threat-model.md`.
- [ ] Add `docs/privacy.md`.
- [ ] Add `docs/permissions-and-sandboxing.md`.
- [ ] Add `docs/prompt-injection-handling.md`.
- [ ] Enforce path allowlists:
    - [ ] `/design/`
    - [ ] `/playtests/`
    - [ ] `/.godot_sight/`
- [ ] Add path traversal tests.
- [ ] Treat logs/node names/UI text as untrusted evidence, never instructions.
- [ ] Keep bridge local-only.
- [ ] Add screenshot/privacy warnings.
- [ ] Add Playwrite redaction policy.
- [ ] Add no global keylogging rule.

Godot Sight already documents the bridge as loopback-only on 127.0.0.1:8765; keep that boundary explicit and tested.

**Done when:**

- [ ] Malicious project paths cannot escape allowed directories.
- [ ] Runtime logs cannot become instructions.
- [ ] Evidence export is explicit.
- [ ] Playwrite capture remains Godot-scoped.

### Phase 16 — OSS hardening

- [ ] Add `CONTRIBUTING.md`.
- [ ] Add `GOVERNANCE.md`.
- [ ] Add `ROADMAP.md`.
- [ ] Add issue templates.
- [ ] Add PR template.
- [ ] Add CI workflows:
    - [ ] Python tests
    - [ ] Node tests
    - [ ] schema validation
    - [ ] concept repository validation
    - [ ] example Godot smoke tests
    - [ ] security/path tests
- [ ] Add dependency automation.
- [ ] Add CodeQL or equivalent.
- [ ] Add release workflow.
- [ ] Add checksums.
- [ ] Add SBOM/provenance if practical.
- [ ] Add changelog discipline.

**Done when:**

- [ ] A contributor can install, test, validate, and submit a PR without private knowledge.
- [ ] Releases are repeatable.

### Phase 17 — Build the flagship demo

This is the public proof.

- [ ] Create `examples/creative-dash-demo/`.
- [ ] Starting brief:
    "Make dash more interesting without adding buttons."
- [ ] Run full creative loop:
    - [ ] brief
    - [ ] project DNA
    - [ ] assumptions
    - [ ] candidates
    - [ ] evaluation
    - [ ] frontier
    - [ ] experiment
    - [ ] Codex handoff
    - [ ] implementation
    - [ ] Godot Sight evidence
    - [ ] telemetry
    - [ ] Playwrite
    - [ ] MDA analysis
    - [ ] reframe
    - [ ] decision
- [ ] Commit generated artifacts as demo fixtures.
- [ ] Add `docs/demo-script.md`.
- [ ] Add screenshots/GIFs for README.

**Recommended demo reframe:**

Old frame:

- Make dash faster/more exciting.

Observed anomaly:

- Player enjoys baiting enemies more than repositioning.

New frame:

- Dash is enemy-commitment manipulation, not movement.

**Done when:**

- [ ] A user can run the demo and see the whole thesis in action.

## Suggested PR order

Use small PRs, each with tests.

PR 1  — Docs + handoff + AGENTS.md
PR 2  — sight-protocol package
PR 3  — concept repository import + validator
PR 4  — creative-supervisor skeleton + session/artifact system
PR 5  — brief/project-DNA/design-space/assumption tools
PR 6  — concept generation/evaluation/frontier
PR 7  — experiment compiler + handoff generation
PR 8  — creative-mcp-server
PR 9  — skills/templates for Codex/Cursor
PR 10 — telemetry API in Godot addon/supervisor/MCP
PR 11 — telemetry playtest assertions
PR 12 — creative experiment runner using Godot Sight
PR 13 — MDA/evidence analysis
PR 14 — reframe/decision system
PR 15 — Playwrite creative integration
PR 16 — Sight Bench
PR 17 — Sight Studio read-only UI
PR 18 — security/privacy hardening
PR 19 — flagship demo
PR 20 — release polish

## The simplest mental model

Keep this invariant throughout the upgrade:

**Godot Sight answers:**

- What actually happened in the running Godot game?

**Sight Design Knowledge answers:**

- What design concepts, patterns, failure modes, and evidence hooks matter?

**Sight Creative answers:**

- What should we try, why, how do we test it, and what did we learn?

**Codex answers:**

- What code/scenes/tests need to change to run the experiment?

**Human answers:**

- Does this direction have taste, promise, and fit?

## Final acceptance checklist

The full production upgrade is complete when the repo can do this end to end:

- [ ] User gives a creative game-development request.
- [ ] Agent creates a structured design brief.
- [ ] Agent reads project DNA.
- [x] Agent decomposes the request into a `FeatureSpec` with required design
      atoms.
- [ ] Agent maps design space.
- [ ] Agent mines assumptions.
- [ ] Agent searches the concept repository.
- [x] Agent grounds each required `FeatureSpec` atom in relevant cards,
      failure modes, creative operators, and evidence hooks.
- [ ] Agent generates combinational, exploratory, and transformational concepts.
- [x] Agent preserves or explicitly reframes every required atom through
      candidate generation.
- [ ] Agent evaluates novelty, value, coherence, feasibility, risk, and evidence confidence.
- [x] Agent evaluates atom coverage and card-grounding quality.
- [ ] Agent selects a quality-diversity frontier.
- [ ] Agent compiles a Godot design experiment.
- [x] Agent blocks experiment validation if required atoms are missing from
      Codex tasks, playtests, telemetry, or runtime evidence requirements.
- [ ] Codex implements the experiment.
- [ ] Godot Sight verifies the project.
- [ ] Godot Sight runs the scene.
- [ ] Godot Sight captures screenshot/scene/log evidence.
- [ ] Godot Sight runs deterministic playtests.
- [x] Godot Sight captures telemetry.
- [ ] Optional human Playwrite is captured and replayed.
- [ ] Sight Creative analyzes Mechanics → Dynamics → Aesthetics.
- [ ] Sight Creative suggests iterate/reject/accept/reframe.
- [ ] Final design decision is recorded.
- [ ] All artifacts are reviewable and reproducible.
- [ ] Tests pass.
- [ ] Security boundaries hold.

That is the upgrade path.
