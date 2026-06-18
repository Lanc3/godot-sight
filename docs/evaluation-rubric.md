# Evaluation Rubric

Sight Creative must separate different kinds of judgment. Do not collapse everything into one creativity score.

## Scores

```text
novelty
player_value
coherence
surprise
feasibility
generativity
learnability
production_cost
fit_with_project_pillars
risk
evidence_strength
```

Each score must include:

```text
score: 0.0 to 1.0
confidence: 0.0 to 1.0
basis: short explanation
```

## Example

```json
{
  "concept_id": "concept_momentum_debt_001",
  "scores": {
    "novelty": {
      "score": 0.76,
      "confidence": 0.62,
      "basis": "Compared against precedent library and rejected ideas archive."
    },
    "player_value": {
      "score": 0.68,
      "confidence": 0.35,
      "basis": "Predicted MDA fit; no human play evidence yet."
    },
    "evidence_strength": {
      "score": 0.0,
      "confidence": 1.0,
      "basis": "No runtime experiment has been run yet."
    }
  }
}
```

## Rule

Predicted value and evidence-backed value must be separate.

Before runtime or human evidence exists, player-value confidence should be low or medium.
