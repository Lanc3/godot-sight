# Research Foundation

This document maps the relevant creativity/game-design research traditions into concrete system modules.

## Runco & Jaeger: originality + effectiveness

Operational module: `creative_concept_evaluate`

Creativity requires both novelty/originality and value/effectiveness. Random weirdness is not enough. A game concept must create value for the target player experience.

System implication:

```text
creative_score must separate novelty from player value.
```

## Margaret Boden: three creativity modes

Operational module: `creative_concept_generate`

Generate candidates across:

- **Combinational creativity**: combine existing ideas, mechanics, genres, or interaction structures.
- **Exploratory creativity**: search within an existing design space.
- **Transformational creativity**: alter the rules/assumptions of the design space itself.

System implication:

```text
concept.creativity_mode = combinational | exploratory | transformational
```

## Geraint Wiggins: conceptual spaces and creative traversal

Operational module: `creative_design_space_map`

Represent the current design space as axes, constraints, rules, assumptions, and traversal operations.

System implication:

```text
DesignSpace = axes + constraints + assumptions + open_regions + forbidden_regions
```

## Ritchie / Jordanous: evaluation of creative systems

Operational module: `creative_concept_evaluate`, `creative_evidence_analyze`, `sight-bench`

Do not rely on vague claims that a system is creative. Define the criteria and evaluate against them.

System implication:

```text
Every evaluation must state criterion, score, confidence, and basis.
```

## MDA: Mechanics → Dynamics → Aesthetics

Operational module: `creative_mda_analyze`

Designers implement mechanics. Mechanics create runtime dynamics. Players experience aesthetics.

System implication:

```text
The system must evaluate running behavior, not just concept prose.
```

## Togelius / Shaker / Yannakakis: PCG and experience-driven generation

Operational module: `creative_experiment_compile`, telemetry, playtests, evidence analysis

Generation should be driven by target player experience and runtime feedback.

System implication:

```text
A concept is incomplete until it has an experiment and evidence plan.
```

## Dorst & Cross: problem-solution co-evolution

Operational module: `creative_reframe_suggest`

Creative design often changes the problem while exploring solutions.

System implication:

```text
The system must distinguish iteration from reframing.
```

## Human-AI co-creativity

Operational module: Playwrite + decision log + Sight Studio

The agent expands, tests, compares, and reframes. The human remains the taste gate.

System implication:

```text
The system may recommend, but accepted creative direction must be recorded.
```

## System mapping

| Research idea | System module |
|---|---|
| Originality + effectiveness | concept evaluation |
| Combinational/exploratory/transformational creativity | generation modes |
| Conceptual spaces | design-space map |
| Creative-system evaluation | scoring rubrics and benchmarks |
| Mechanics/Dynamics/Aesthetics | MDA analysis |
| Experience-driven PCG | evidence-driven experiments |
| Problem-solution co-evolution | reframing |
| Human-AI co-creativity | Playwrite, decision log, Studio |
