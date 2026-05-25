# Failure Report Contract

Failure reports turn raw tool output into actionable debugging evidence.

## Report Files

Each run creates:

```text
.godot_sight/runs/<run_id>/
  command.json
  result.json
  logs.txt
  scene_tree.json
  runtime_state.json
  screenshots/
  report.md
```

## Markdown Report Structure

```md
# Godot Sight Failure Report

Status:
Command:
Run ID:
Project:
Scene:

## Summary

## Failure

## Evidence

## Likely Causes

## Suggested Next Actions

## Raw Paths
```

## Agent Use

The report must be concise enough for an agent to read back into context.

Do not include huge logs inline. Link to log files and include only relevant excerpts.
