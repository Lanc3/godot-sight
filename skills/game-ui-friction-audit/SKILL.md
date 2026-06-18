---
name: game-ui-friction-audit
description: Use for creative UI, HUD, menu, onboarding, tutorial, feedback, or interaction-design work in Godot. Requires screenshot, scene-tree, and playtest evidence where possible.
argument-hint: "[ui | hud | menu | onboarding | feedback | interaction]"
user-invocable: true
allowed-tools: Read, Glob, Grep, Shell, CallMcpTool, AskQuestion
---

# Game UI Friction Audit

UI creativity is not visual novelty alone. It must reduce confusion, improve feedback, reveal state, or increase expressive power.

## Audit checklist

1. What user task is being supported?
2. What does the player need to know right now?
3. What state must be visible?
4. What feedback confirms success/failure?
5. What is the recovery path after mistake?
6. What can be recognized instead of remembered?
7. What can be removed?
8. What Godot Sight screenshot proves the state?
9. What playtest assertion proves the interaction?

## Required evidence

For UI changes, gather at minimum:

```text
godot_sight_run_scene
godot_sight_get_scene_tree
godot_sight_screenshot
godot_sight_run_playtest, when interaction exists
godot_sight_get_logs
godot_sight_stop
```

Use `assert_node_visible`, `assert_text_contains`, `mouse_click`, and `screenshot` playtest steps where possible.
