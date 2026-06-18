# Contributing to the Sight Design Knowledge Repository

## Contribution rules

Every new card must:

- Use the correct schema family.
- Contain original text.
- Include at least one `source_refs` entry.
- Include actionable evidence requirements.
- Include Godot Sight checks or telemetry signals.
- Include failure modes or false-positive risks where applicable.
- Pass `python tools/validate_repository.py .`.

## Do not contribute

- Scraped article text.
- Book excerpts.
- Proprietary studio documents.
- Leaked design docs, code, or assets.
- Long copied passages from external sources.
- Cards with definitions only and no evidence hooks.

## Review statuses

- `draft`: written but not trusted yet.
- `reviewed`: human checked for correctness, license safety, and usefulness.
- `validated`: used successfully in at least one real creative session.
- `deprecated`: replaced, merged, or found misleading.

## Good card standard

A good card does not merely explain a term. It helps an agent:

1. Ask better design questions.
2. Predict failure modes.
3. Generate better alternatives.
4. Compile an experiment.
5. Decide which Godot Sight evidence to collect.
6. Avoid overclaiming beyond the evidence.
