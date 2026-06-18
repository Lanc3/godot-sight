# Creative Generation

Concept generation must produce structured ConceptCards, not loose prose.

## Creativity modes

### Combinational

Combine existing mechanics, genres, aesthetics, UI patterns, or failure modes.

Example:

```text
deckbuilder + city builder
stealth + information warfare
farming + illegal biotech risk management
```

### Exploratory

Search within the current design space by varying axes:

```text
risk level
time pressure
information visibility
reward frequency
failure severity
control complexity
resource scarcity
feedback clarity
```

### Transformational

Break an assumption and change the design space:

```text
What if being seen is not failure?
What if health is reputation?
What if movement speed creates debt?
What if the map is time, not space?
```

## Required output shape

```json
{
  "concepts": [
    {
      "id": "concept_...",
      "title": "...",
      "creativity_mode": "transformational",
      "target_aesthetics": [],
      "broken_assumptions": [],
      "core_change": "...",
      "mda_prediction": {},
      "minimum_playable_slice": {},
      "risks": []
    }
  ]
}
```

## Rule

Generate at least:

- 3 combinational concepts
- 3 exploratory concepts
- 3 transformational concepts

Then evaluate and select a frontier.
