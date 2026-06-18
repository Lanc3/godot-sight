# Quality-Diversity Frontier

Do not pick only the highest average score. That usually produces safe, derivative ideas.

The frontier should preserve diverse promising candidates.

## Frontier buckets

```text
safe_high_value
high_novelty
transformational
low_cost_prototype
high_legibility
high_generativity
```

## Selection rule

Select at least one candidate from different buckets when possible.

Example:

```json
{
  "frontier": [
    {
      "bucket": "safe_high_value",
      "concept_id": "concept_stamina_dash_refresh_002"
    },
    {
      "bucket": "high_novelty",
      "concept_id": "concept_momentum_debt_001"
    },
    {
      "bucket": "transformational",
      "concept_id": "concept_dash_enemy_perception_003"
    }
  ]
}
```

## Tie-breakers

1. Clearer minimum playable slice.
2. Better evidence plan.
3. Lower implementation cost.
4. Higher generativity.
5. Better fit with design pillars.

## Rule

A frontier is not a final decision. It is a selection of experiments worth testing.
