# Concept Repository

The Sight Design Knowledge concept repository lives at:

```text
design-reference/concept-repository/
```

It is the project-local game-design vocabulary used by Sight Creative before
implementation work starts. The seed repository contains 200 structured cards:

| Family | Count | Purpose |
|---|---:|---|
| Concepts | 40 | Core design vocabulary such as agency, feedback, pacing, and onboarding. |
| Patterns | 50 | Reusable mechanics and system patterns such as dash, parry, inventory, and fog of war. |
| Failure modes | 50 | Common ways designs break, such as unclear feedback or dominant strategies. |
| Creative operators | 30 | Combinational, exploratory, transformational, and constraint operators. |
| Evidence hooks | 30 | Runtime proof templates that map claims to Godot Sight checks and telemetry. |

## Validation

Run:

```bash
python design-reference/concept-repository/tools/validate_repository.py design-reference/concept-repository
```

The validator checks card counts, required fields, ID uniqueness, source
references, evidence requirements, Godot Sight checks, and telemetry signals.

## Search

Run:

```bash
python design-reference/concept-repository/tools/search_repository.py design-reference/concept-repository --id concept.agency
python design-reference/concept-repository/tools/search_repository.py design-reference/concept-repository --category player_experience
python design-reference/concept-repository/tools/search_repository.py design-reference/concept-repository --tag run_playtest
```

Search returns compact JSON records with card IDs, names, paths, evidence
requirements, Godot Sight checks, and telemetry signals. Codex should use this
before generating creative concepts so design proposals are grounded in shared
vocabulary and testable evidence.

## FeatureSpec Grounding

Cards are not considered "used" merely because their IDs appear in
`knowledge_refs`. A card has shaped a design only when its questions,
operators, risks, telemetry signals, or evidence hooks are promoted into a
`FeatureSpec` atom and then survive into the generated concepts, experiment,
playtest, telemetry plan, and evidence analysis.

For example, an enemy/XP request should connect:

- health bars to `pattern.health`, `concept.feedback`, and legibility risks;
- XP drops to `pattern.loot_drop`, `concept.reward`, and weak-reward risks;
- XP totals to `concept.resource`, `concept.source`, `concept.sink`, and
  resource-starvation risks;
- level-up to `concept.progression_loop`, `pattern.upgrade`, and state-change
  evidence hooks.

Experiment validation must fail if required atoms lose this grounding before
implementation.

## Evidence Contract

Every card must connect design language to evidence by including:

- `evidence_requirements`
- `godot_sight_checks`
- `telemetry_signals`
- source references from `sources/source-registry.json`

Concept and pattern cards must also include relevant failure modes so agents can
reason about what could go wrong before compiling experiments.
