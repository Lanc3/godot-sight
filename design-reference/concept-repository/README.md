# Sight Design Knowledge Repository Seed

This is a starting game-design concept repository for Sight Creative and Godot Sight.

It contains **200 fully populated structured cards**:

| Family | Count | Purpose |
|---|---:|---|
| Concepts | 40 | Core design vocabulary such as core mechanic, agency, feedback, pacing, economy, onboarding, and tutorialization. |
| Patterns | 50 | Reusable mechanic and system patterns such as dash, parry, stealth visibility, quest, inventory, fog of war, boss phase, health, and status effect. |
| Failure modes | 50 | Common ways game design breaks, such as unclear feedback, dominant strategy, false choice, power creep, poor focus state, and scope creep. |
| Creative operators | 30 | Combinational, exploratory, transformational, and constraint operators for generating stronger ideas. |
| Evidence hooks | 30 | Runtime proof templates that map design claims to Godot Sight checks, telemetry, screenshots, playtests, and Playwrites. |

## Why this exists

A game-development agent needs more than code context. It needs a design vocabulary, failure-mode memory, creative mutation operators, and evidence hooks that tell it how to prove claims in a running game.

This repository is designed to support:

```text
creative brief
→ project DNA
→ design-space map
→ assumption mining
→ precedent / concept lookup
→ concept generation
→ concept evaluation
→ experiment compilation
→ Godot Sight evidence
→ MDA analysis
→ reframe or decision record
```

## Important licensing rule

The card content in this seed is original project content. External sources are kept only as references in `sources/source-registry.json`.

Do **not** populate this repository by scraping articles, books, wikis, or proprietary game-design documents. Store original summaries, citations, evidence hooks, and project-local learning instead.

## Layout

```text
cards/
  concepts/
  patterns/
  failure_modes/
  operators/
  evidence_hooks/

schemas/
sources/
docs/
tools/
examples/
index.json
```

## Validate

```bash
python tools/validate_repository.py .
```

Expected result:

```text
OK
total_cards: 200
```

## How Codex should use this

Codex or another agent should search these cards before creative implementation work. Cards are meant to answer:

- What concept or pattern is involved?
- What usually goes wrong?
- What creative operators can transform it?
- What Godot Sight evidence would prove it works?
- What telemetry should be emitted?
- What should be recorded in the design decision log?

## Status

All cards are marked `draft`. They are high-quality seed material, not project-validated truth. Promote cards to `reviewed` or `validated` only after human review and/or successful use in a real creative session.
