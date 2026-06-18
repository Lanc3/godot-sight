# Product Vision

Agents are good at producing plausible ideas and code. They are weak at situated creative judgment. Game design quality is emergent: mechanics produce runtime dynamics, and those dynamics produce player experience.

Godot Sight gives the agent eyes and hands inside a running Godot game.

Sight Creative adds a production creative loop:

```text
creative hypothesis
→ concept generation
→ evaluation
→ experiment compilation
→ Codex implementation
→ Godot Sight evidence
→ MDA analysis
→ reframing
→ decision memory
```

## Problem

Typical coding agents jump from a vague creative request to implementation. For game design and UI, that is wrong because the important question is not whether a feature compiles. The important question is whether the running game produces the intended player experience.

## Thesis

Creativity for game-development agents should be operationalized as:

```text
valuable design-space expansion
+ testable playable experiments
+ runtime evidence
+ human/telemetry feedback
+ reframing when evidence reveals a better problem
```

## Existing foundation

Godot Sight already provides runtime evidence:

- verify project
- run scene
- inspect runtime state
- inspect scene tree
- screenshot viewport
- inject input actions
- run deterministic playtests
- capture Playwrites
- replay Playwrites
- promote Playwrites into wrapper playtests
- read latest reports and logs

## What Sight Creative adds

Sight Creative provides:

- design brief creation
- project DNA extraction
- design-space mapping
- assumption mining
- precedent search
- card-grounded feature decomposition
- production-quality decomposition for feedback, visual design, UI/UX,
  effects, polish, and screenshot evidence
- concept generation across creativity modes
- novelty/value/coherence/feasibility evaluation
- quality-diversity frontier selection
- experiment compilation
- Godot Sight evidence orchestration
- telemetry analysis
- MDA analysis
- reframing proposals
- design-decision memory
- benchmarks
- local review UI

## Target users

- Solo Godot developers using Codex/Cursor/Claude Desktop.
- Game studios experimenting with agent-assisted design.
- Researchers evaluating computational creativity in games.
- Open-source contributors building agentic game-development infrastructure.

## Non-goals

- Fully automate taste.
- Claim an idea is fun without evidence.
- Replace human creative direction.
- Support all engines before the Godot implementation is excellent.
- Build cloud-first analytics or hosted services.

## Product success criteria

The system succeeds when an agent can take a creative game-design request and produce:

1. Several meaningfully different design alternatives.
2. Explicit assumptions and novelty comparisons.
3. A playable Godot experiment.
4. Godot Sight runtime evidence proving mechanics, feedback, visual
   readability, UI/UX clarity, and polish.
5. Human or telemetry evidence where relevant.
6. An MDA analysis.
7. A decision to accept, reject, iterate, or reframe.
