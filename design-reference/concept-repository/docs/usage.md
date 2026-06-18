# Usage Guide

## Recommended agent flow

1. Search concept and pattern cards related to the user's request.
2. Pull failure modes before proposing implementation.
3. Use creative-operator cards to generate alternatives.
4. Use evidence-hook cards to compile a Godot Sight experiment.
5. After running the prototype, interpret evidence with MDA:
   - Mechanics: what was implemented?
   - Dynamics: what happened at runtime?
   - Aesthetics: what player experience was supported, contradicted, or not yet evidenced?
6. Record decision: accept, reject, iterate, or reframe.

## Example prompt to Codex

```text
Use the design knowledge repository before changing this mechanic.
Search for movement, dash, risk/reward, feedback, and failure modes.
Generate combinational, exploratory, and transformational variants.
Compile the selected candidate into a Godot Sight experiment with evidence hooks.
```

## Evidence confidence

The repository distinguishes predicted design value from evidence-backed value:

- No runtime evidence: low confidence.
- Functional Sight evidence: medium confidence.
- Telemetry evidence: medium-high confidence.
- Human Playwrite evidence: high confidence.
- Repeated playtest evidence: high confidence.

Passing a functional test does not prove fun. It proves the behavior exists.
