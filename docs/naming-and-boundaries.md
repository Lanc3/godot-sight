# Naming and Boundaries

This project should remain layered. Do not collapse all functions into "Godot Sight."

## Product layers

```text
Godot Sight        = runtime evidence layer
Sight Creative     = creative experimentation layer
Sight Protocol     = schemas, artifact contracts, migrations, validators
Sight Bench        = benchmark and evaluation suite
Sight Studio       = local review UI
```

## Component boundaries

### Godot Sight

Owns factual runtime evidence:

- process supervision
- project verification
- running scenes
- bridge communication
- screenshots
- scene tree
- input injection
- deterministic playtests
- Playwrite capture/replay/promotion
- runtime reports

### Sight Creative

Owns creative design workflow:

- briefs
- project DNA
- design-space maps
- assumption maps
- concepts
- evaluations
- experiments
- MDA analysis
- reframing
- design decisions

### Sight Protocol

Owns data contracts:

- JSON Schemas
- YAML conventions
- artifact validation
- migrations
- examples

### Sight Bench

Owns evaluation:

- benchmark projects
- benchmark tasks
- automatic graders
- human grading export
- evidence coverage reports

### Sight Studio

Owns human review:

- session timeline
- concept cards
- evaluation matrix
- screenshot grid
- telemetry timeline
- Playwrite replay summary
- reframe diff
- decision log

## Naming rule

Use **Godot Sight** for the runtime evidence product. Use **Sight Creative** for the creative workflow. Use **Sight Protocol** for schemas and artifact contracts.
