# Precedent Library

The precedent library gives the agent negative and positive creative memory.

It helps answer:

```text
What is this idea similar to?
What is overused?
What has failed before?
What axes are underexplored?
What risks are common?
```

## License hygiene

Do not scrape copyrighted design breakdowns, proprietary docs, or long text from commercial games into the repository.

The open-source library should be:

- hand-authored
- abstract
- pattern-based
- license-safe
- free of copyrighted descriptions or assets

Users may add private precedents under:

```text
/design/private_precedents/
```

Those should not be committed by default.

## Entry structure

```yaml
id: movement.dash.cooldown
name: Cooldown dash
common_in:
  - action platformer
  - roguelike
common_patterns:
  - dash has cooldown
  - dash grants speed burst
common_failure_modes:
  - becomes mandatory rhythm
  - weak feedback makes cooldown feel unresponsive
underexplored_axes:
  - delayed cost
  - enemy-visible cost
  - world-state cost
creative_mutations:
  - make cost informational
  - make cost transferable
  - make cost spatially persistent
```

## Novelty comparison

`creative_precedent_search` should return:

```text
near_matches
overused_patterns
underexplored_axes
novelty_risks
novelty_confidence
```
