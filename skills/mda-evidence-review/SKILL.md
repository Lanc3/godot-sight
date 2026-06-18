---
name: mda-evidence-review
description: Use after a creative Godot experiment has runtime evidence. Analyze whether the implemented mechanics produced the expected dynamics and aesthetics. Requires Godot Sight evidence, screenshots, playtests, telemetry, or Playwrite replay evidence.
argument-hint: "[evidence-path-or-session]"
user-invocable: true
allowed-tools: Read, Glob, Grep, Shell, CallMcpTool, AskQuestion
---

# MDA Evidence Review

Review the experiment through Mechanics → Dynamics → Aesthetics.

## Required questions

1. What mechanics were implemented?
2. What dynamics were predicted?
3. What dynamics were actually observed?
4. What target aesthetics were intended?
5. What aesthetics have evidence?
6. What evidence is missing?
7. What degenerate strategies appeared?
8. What did the player ignore, repeat, or misunderstand?
9. Should the design be accepted, iterated, rejected, or reframed?

## Required output

Create or update:

```text
/design/creative_sessions/<session_id>/mda-analysis.md
/design/creative_sessions/<session_id>/evidence/<experiment_id>.evidence.json
```

Use confidence levels. Do not claim the experiment is fun unless human play evidence supports it.
