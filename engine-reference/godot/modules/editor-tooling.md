# Godot Editor & Tooling — Quick Reference

Last verified: 2026-05-25 | Engine: Godot 4.6

## What Changed Since ~4.3 (LLM Cutoff)

### 4.6 Changes
- **`EditorDock` class** — specialized container for plugin docks with layout control.
- **`EditorPlugin.add_dock(dock: EditorDock)`** is the preferred way to register a plugin dock.
- **`EditorPlugin.add_control_to_dock(slot, control, shortcut)`** is **deprecated** — use `add_dock()` instead.
- Flexible dock drag-and-drop with blue outline preview (UX, not API).
- Most editor panels support floating windows (except Debugger).
- Editor "Modern" theme is the new default; classic is opt-in via Editor Settings.
- New "Select Mode" (`v` key) prevents accidental transforms; old mode renamed "Transform Mode" (`q` key).
- Plugin auto-loads can be registered/unregistered through the plugin lifecycle.

### 4.5 Changes (in training data partially)
- **Live translation preview** — test GUI layouts in different locales in-editor.
- **Live Preview** in Quick Open dialog.
- **Drag resource → script editor** auto-generates `@export` variable for it.

## The `@tool` Annotation

Per [Godot 4.6 docs](https://docs.godotengine.org/en/latest/tutorials/plugins/running_code_in_the_editor.html):

- Adding `@tool` at the top of a script causes it to **run inside the editor** (in addition to runtime).
- Every callback — including `_ready`, `_process`, `_physics_process`, signal handlers — fires while the script is attached in-editor.
- **Branch with `Engine.is_editor_hint()`** to separate editor-only logic from runtime logic:

```gdscript
@tool
extends Node2D

func _process(delta: float) -> void:
    if Engine.is_editor_hint():
        # Editor-only logic (visual preview, etc.)
        queue_redraw()
    else:
        # Runtime logic
        update_gameplay(delta)
```

### Hard rules for `@tool` scripts

1. **Any GDScript the editor instantiates/uses must also have `@tool`.** Without it, the editor cannot construct instances — the file effectively acts empty. Only static methods, constants, and enums on non-`@tool` scripts are reachable.
2. **Extending a `@tool` script does NOT inherit `@tool`.** Subclasses must add `@tool` explicitly or tool behavior is disabled.
3. **Static variables in non-`@tool` scripts return `null` when read from a `@tool` script** — silently, with no error or warning. Symptom: editor-time code reading the static returns `null`.
4. **`@tool` on autoloads is high-risk.** Autoloads instantiate at editor open and at game start. Editor-side init errors propagate; runtime-only logic without an `is_editor_hint()` guard runs in the editor too.
5. **`@tool` scripts in exported builds** still run their full logic at runtime — adding `@tool` does not gate behavior to "editor only." Use `Engine.is_editor_hint()` to guard.
6. **`print()` in a `@tool` script during editor execution** goes to the editor's **Output panel**, not the runtime log. Debug accordingly.

## `EditorPlugin` Lifecycle

The plugin entry-point script **must** be `@tool` and **must** extend `EditorPlugin`. Anything else and the editor will refuse to load it. Per [Making plugins — Godot 4.6](https://docs.godotengine.org/en/4.6/tutorials/plugins/editor/making_plugins.html):

```gdscript
@tool
extends EditorPlugin

var dock: EditorDock

func _enter_tree() -> void:
    # Initialize plugin. Called when plugin is activated.
    dock = EditorDock.new()
    dock.title = "My Dock"
    dock.dock_icon = preload("res://addons/my_plugin/icon.png")
    dock.default_slot = EditorDock.DOCK_SLOT_RIGHT_UL
    var content := preload("res://addons/my_plugin/dock_content.tscn").instantiate()
    dock.add_child(content)
    add_dock(dock)

func _exit_tree() -> void:
    # Clean up. Called when plugin is deactivated.
    if dock:
        remove_dock(dock)
        dock.queue_free()
        dock = null
```

### Dock slot enum

| Constant | Value | Default contents |
|----------|-------|------------------|
| `DOCK_SLOT_LEFT_UL` | 0 | (empty) |
| `DOCK_SLOT_LEFT_BL` | 1 | (empty) |
| `DOCK_SLOT_LEFT_UR` | 2 | Scene, Import |
| `DOCK_SLOT_LEFT_BR` | 3 | (empty) |
| `DOCK_SLOT_RIGHT_UL` | 4 | Inspector, Node, History |
| `DOCK_SLOT_RIGHT_BL` | 5 | (empty) |
| `DOCK_SLOT_RIGHT_UR` | 6 | (empty) |
| `DOCK_SLOT_RIGHT_BR` | 7 | FileSystem, History (BL) |
| `DOCK_SLOT_BOTTOM` | 8 | Output, Debugger, Animation |

## Splitting Editor and Runtime Code

A common project-level mistake: putting both `EditorPlugin` lifecycle code and runtime addon code in the same `.gd` file. This breaks **exported games** because Godot will not run an `EditorPlugin` subclass in a non-editor build, but it will still try to instantiate the script.

**Correct pattern** — two files:

```
addons/<my_addon>/
├── plugin.cfg              ← script entry points to godot_<my_addon>_plugin.gd
├── godot_<my_addon>_plugin.gd   ← @tool extends EditorPlugin (editor-only)
└── <my_addon>.gd                ← runtime addon code (no @tool needed if not used in editor)
```

`plugin.cfg`:
```ini
[plugin]
name="My Addon"
script="godot_my_addon_plugin.gd"
```

The runtime `<my_addon>.gd` is added to the scene tree (often as an autoload or instantiated by the plugin) and does NOT inherit `EditorPlugin` — it inherits `Node` or whatever runtime base is appropriate.

This separation is what `godot_sight_bridge` uses — see `addons/godot_sight_bridge/` for a working reference.

## `RenderingServer.global_shader_parameter_set` — Editor-Only

Per `RenderingServer` runtime warnings:

- Calling `RenderingServer.global_shader_parameter_set` at runtime emits the warning **"This function should never be used outside the editor, it can severely damage performance."**
- Use `Engine.is_editor_hint()` to guard:

```gdscript
func _update_warp_parameter(value: float) -> void:
    if Engine.is_editor_hint():
        RenderingServer.global_shader_parameter_set(&"warp_intensity", value)
    else:
        # Runtime: set on the material directly or use shader uniform
        $WarpEffect.material.set_shader_parameter(&"warp_intensity", value)
```

Setting a parameter that has not been declared in Project Settings → Rendering → Global Shader Parameters emits `"Parameter X is null"` even in the editor.

## Custom Inspectors and Custom Types

Brief pattern reference (see [official docs](https://docs.godotengine.org/en/4.6/tutorials/plugins/editor/making_plugins.html) for full examples):

- **`add_custom_type(type, base, script, icon)`** — registers a new node/resource type in the editor. The backing script does not need `@tool` but typically benefits from it.
- **`EditorInspectorPlugin`** — adds custom property editors. Register via `add_inspector_plugin(plugin)` in `_enter_tree`, remove in `_exit_tree`.
- **`EditorScript`** — one-off scripts you can run via Tools → Run from the editor. Must be `@tool`.

## Common Mistakes

- **`@tool` on an `EditorPlugin` subclass forgotten** — plugin silently fails to load. Always `@tool` on the plugin entry script.
- **Subclass of a `@tool` script forgets `@tool`** — child loses tool behavior, no warning.
- **Editor and runtime code in the same script** — breaks exported builds. Split into plugin script + runtime script.
- **Calling `RenderingServer.global_shader_parameter_set` at runtime without an `is_editor_hint()` guard** — emits performance warnings.
- **Heavy work in `@tool` `_process`** — lags the editor. Guard with `is_editor_hint()` or skip the work.
- **`@tool` autoloads** that run init logic in the editor — fragile. Guard every `_ready` branch.
- **Looking for `print()` output in the runtime log** when the script is editor-active — it goes to editor Output instead.
- **Using `add_control_to_dock()` in new code** — deprecated in 4.6; use `add_dock(EditorDock.new())`.
- **Forgetting `remove_dock()` + `queue_free()` in `_exit_tree`** — memory leak and orphaned UI when the plugin is reloaded.

## References

- [Running code in the editor — Godot latest](https://docs.godotengine.org/en/latest/tutorials/plugins/running_code_in_the_editor.html)
- [Making plugins — Godot 4.6](https://docs.godotengine.org/en/4.6/tutorials/plugins/editor/making_plugins.html)
- [EditorPlugin class — Godot 4.6](https://docs.godotengine.org/en/4.6/classes/class_editorplugin.html)
- [EditorDock class — Godot 4.6](https://docs.godotengine.org/en/4.6/classes/class_editordock.html)
- Project example: `addons/godot_sight_bridge/` (plugin script + runtime script split)
