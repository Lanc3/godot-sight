# Godot Master — Subsystem Playbooks

One playbook per Godot subsystem. Each playbook follows the same shape:

- **When to use** — the situations that trigger this playbook
- **Required reads** — docs to consult before touching code
- **Key 4.6 gotchas** — facts the LLM training data does not have
- **Specialist** — who to delegate to (or "do it yourself" boundary)
- **Sight composition** — the `godot-sight` scenario to close the loop

Use this together with [SKILL.md § Decision Matrix](SKILL.md). The matrix picks the playbook; this file runs it.

---

## GDScript

**When to use:** any `.gd` file authoring or refactor — new scripts, signal wiring, autoload logic, gameplay code.

**Required reads:**
1. `docs/engine-reference/godot/deprecated-apis.md` — the entire "Methods & Properties" + "Patterns" tables
2. `docs/engine-reference/godot/current-best-practices.md` § GDScript

**Key 4.6 gotchas:**
- **Variadic args** (4.5): `func log(prefix: String, values: Variant...) -> void` is valid — don't suggest the old workaround of passing arrays.
- **`@abstract`** (4.5): use it to enforce overrides. The model often invents the abstract pattern as a doc-comment convention; the keyword is real.
- **`duplicate_deep()`** (4.5): use for nested resources. Plain `duplicate()` only copies the top level.
- **`yield` is dead** — always `await signal`. Catch this in code review.
- **String-based `connect()` is dead** — `signal.connect(callable)`. Same in code review.
- **`Texture2D` shader param type is dead** (4.4) — use `Texture` base type in `uniform`.
- **Typed `Array[T]` / `Dictionary`** preferred for compiler optimizations. Add types in every refactor.

**Specialist:**
- Do it yourself: one-liners, comment additions, log messages, simple signal hookups.
- Delegate to `godot-gdscript-specialist`: new script >50 lines, state machines, signal architectures, autoload design, generic system code.
- Escalate to `godot-specialist`: GDScript-vs-C# or GDScript-vs-GDExtension decisions.

**Sight composition:** after **every** edit → `verify_project`. After a logical chunk → `run_scene` + `get_logs`. Per `godot-sight` Scenario A or E.

---

## Shaders

**When to use:** any `.gdshader` / `.gdshaderinc` edit, material setup, post-processing chain.

**Required reads:**
1. `docs/engine-reference/godot/modules/rendering.md` — full file (it's short)
2. `.cursor/rules/shader-code.mdc` — naming, performance budgets

**Key 4.6 gotchas:**
- **D3D12 is default on Windows** (4.6, was Vulkan). Test shaders on the actual backend the project uses; some Vulkan-specific assumptions don't apply.
- **Glow processes before tonemapping** (4.6) — old setups will look different. If a screen-blend look is desired, the new pipeline is closer; tune intensity in `WorldEnvironment`.
- **`Texture2D` uniform → `Texture`** (4.4). Old type still compiles in some cases but is deprecated.
- **Shader Baker** (4.5) — pre-compiles shaders to remove startup hitching. Recommend enabling for projects with many shader variants (this project has 41 `.gdshader` files).
- **SMAA 1x** (4.5) is now an AA option — sharper than FXAA, cheaper than TAA. Worth recommending over FXAA.
- **Stencil buffer** (4.5) — available for masking / portal effects.
- **Compositor + CompositorEffect** (4.3+) for post-processing — never use manual viewport chains.

**Common runtime traps:**
- `RenderingServer.global_shader_parameter_set` requires the parameter to be declared in Project Settings → Rendering → Global Shader Parameters. Setting an undeclared param emits "Parameter X is null" and is editor-only.
- Hot-reloading a `.gdshader` while the scene is running occasionally leaves the old compiled variant cached. If a shader change "didn't apply", `stop` and `run_scene` fresh.

**Specialist:** delegate to `godot-shader-specialist` for any shader >20 lines, any post-process, any custom Compositor effect. Do simple uniform / default-value tweaks yourself.

**Sight composition:** `verify_project` → `run_scene` → `screenshot` (the shader is invisible until it renders). Per `godot-sight` Scenario B.

---

## Scenes & Nodes

**When to use:** editing `.tscn` / `.scn` files, restructuring node hierarchies, renaming nodes, changing inheritance.

**Required reads:**
1. `docs/engine-reference/godot/current-best-practices.md` (refresher on `@onready`, typed vars)
2. The scene's own file (look at `[node ...]` blocks before editing)

**Key 4.6 gotchas:**
- **UID drift:** every scene has a `uid://...` line. If you copy-paste a scene, regenerate the UID — Godot will assign one on import, but stale collisions cause "scene not loading" errors.
- **`TileMapLayer`** replaces `TileMap` (since 4.3) — one node per layer.
- **`VisibleOnScreenNotifier2D/3D`** replaces `VisibilityNotifier*` (4.0).
- **Scene tile rotation** (4.6) — `TileMapLayer` scene tiles can now be rotated like atlas tiles.
- **`@tool` scripts on scene nodes** run in the editor. Guard runtime-only logic with `Engine.is_editor_hint()`.

**Common traps:**
- Renaming a node breaks every `$NodePath` reference. Search `scripts/**` for the old name before saving.
- `@onready var x = %SomeNode` requires `SomeNode` to have **Scene Unique Name** enabled (the `%` prefix in the scene tree). Otherwise it resolves to `null` silently.
- Sub-resources embedded with `ext_resource` paths are version-controlled — moving the parent script invalidates the path.

**Specialist:** do it yourself unless you're restructuring a large scene tree (>10 nodes moved). Then delegate to `godot-specialist` for architecture review.

**Sight composition:** after any `.tscn` save → `verify_project` + `run_scene` + `get_scene_tree`. Confirm the live tree matches your intent. Per `godot-sight` Scenario E.

---

## UI (Control Nodes & Themes)

**When to use:** editing any `Control` subclass, building menus / HUDs / dialogs, modifying themes, focus handling, localization.

**Required reads:**
1. `docs/engine-reference/godot/modules/ui.md` — full file
2. `.cursor/rules/ui-code.mdc`

**Key 4.6 gotchas:**
- **Dual-focus system** (4.6) — mouse/touch focus is now **separate** from keyboard/gamepad focus. `grab_focus()` only affects keyboard/gamepad. Test with both input methods.
- **`FoldableContainer`** (4.5) — built-in accordion node. Use instead of custom show/hide logic.
- **Recursive Control disable** (4.5) — `mouse_filter` and similar can propagate to children with a single property.
- **Screen reader support** (4.5+) — Control nodes integrate with AccessKit. If accessibility matters, design with this in mind.
- **Live translation preview** (4.5+) — use `tr()` for all visible strings; preview in editor.

**Common traps:**
- `Theme` overrides on a node bypass the inherited theme. Use sparingly.
- Anchors + margins behave differently from `size_flags_*` — pick one approach per container.
- `Control.gui_input` only fires for `MOUSE_FILTER_PASS` or `STOP`; `IGNORE` silently swallows the chain.

**Specialist:** delegate to `godot-gdscript-specialist` for new UI scripts; otherwise do it yourself. Visual / theme design is a UX-designer / art-director call, not engine.

**Sight composition:** `verify_project` → `run_scene` → `screenshot` (before + after the change). For multi-state UI (menus, dialogs), `input_action` between screenshots. Per `godot-sight` Scenario D.

---

## Physics 2D

**When to use:** editing any 2D physics body (`Area2D`, `RigidBody2D`, `CharacterBody2D`, `StaticBody2D`), collision shapes, layer masks, 2D raycasting.

**Required reads:**
1. [`docs/engine-reference/godot/modules/physics-2d.md`](../../../docs/engine-reference/godot/modules/physics-2d.md) — full file
2. `docs/engine-reference/godot/current-best-practices.md` § Navigation (only if pathfinding is involved)

**Key facts:**
- **2D physics is unchanged** in 4.4–4.6 per `modules/physics.md`. The model's training-data knowledge is still valid here.
- **Layer / mask** are two different things: `collision_layer` is **what I am**, `collision_mask` is **what I detect**. Reversing them is the #1 cause of "the bullet doesn't hit the enemy."
- **`Area2D` overlap signals** (`body_entered` / `area_entered`) fire on the **next physics tick**, not synchronously when the body enters. For instant detection use `get_overlapping_bodies()` after the move.
- **`move_and_collide` vs `move_and_slide`** — slide is for character controllers (kinematic), collide is for one-shot tests (projectiles). Using slide for projectiles wastes work and can produce sliding-along-walls bullets.
- **One-way collision** is a Collision Shape 2D property, not a body property.

**Common traps:**
- Setting `body.process_mode = Node.PROCESS_MODE_DISABLED` does **not** disable physics — set `freeze = true` (RigidBody2D) or remove from the tree.
- `Area2D.monitoring = false` stops detection but does not stop being detected. Set both `monitoring` and `monitorable` if you want full isolation.

**Specialist:** do it yourself for collision shape tweaks; delegate to `godot-gdscript-specialist` for new physics-bound scripts >50 lines.

**Sight composition:** `verify_project` → `run_scene` → `input_action` (drive the collision) → `get_logs` (look for physics warnings). Per `godot-sight` Scenario C.

---

## Physics 3D

**When to use:** editing any 3D physics body (`CharacterBody3D`, `RigidBody3D`, `StaticBody3D`), joints, 3D raycasting. **This project is 2D — this playbook applies only if 3D is added later.**

**Required reads:**
1. `docs/engine-reference/godot/modules/physics.md` — full file
2. `docs/engine-reference/godot/current-best-practices.md` § Physics

**Key 4.6 gotchas:**
- **Jolt is the default 3D physics engine** (4.6). New projects get Jolt; existing projects keep their setting. Always check Project Settings → Physics → 3D before suggesting joint behavior.
- **`HingeJoint3D.damp`** only works with GodotPhysics3D — Jolt ignores it (with a runtime warning).
- **Determinism / stability** are better in Jolt; collision margins may behave differently.
- **3D physics interpolation rearchitected** (4.5) — moved from `RenderingServer` to `SceneTree`. API unchanged, edge cases differ.
- **`get_world()`** is dead — use `get_world_3d()` (4.0).

**Specialist:** delegate to `godot-specialist` for physics-engine selection; `godot-gdscript-specialist` for movement code.

**Sight composition:** as Physics 2D.

---

## Audio

**When to use:** editing `AudioManager`, `ButtonSoundHelper`, audio bus setup, `AudioStreamPlayer*` usage, music transitions.

**Required reads:**
1. `docs/engine-reference/godot/modules/audio.md`

**Key facts:**
- **No breaking changes** in audio 4.4–4.6. Existing knowledge is valid.
- **Pool `AudioStreamPlayer` nodes** — do not allocate per-sound. The `modules/audio.md` doc has the canonical pool pattern; this project's `AudioManager` already follows it.
- **Buses**: `Master` → `Music` / `SFX` / `UI` / `Voice` is the default convention. Set bus on the player, not on the stream.
- **`AudioStreamPlayer.max_polyphony`** controls how many concurrent voices a single player can produce. Default 1 (older versions implicitly used 1 too). Bump for SFX players.
- **3D spatial audio**: `AudioStreamPlayer3D.max_distance` + `attenuation_model` + `unit_size`. Test in-scene.

**Common traps:**
- `volume_db` is logarithmic; `-80 dB` is effectively silent, `0 dB` is unity. Don't tween linearly between `-80` and `0` — use `Tween.tween_property` with `TRANS_EXPO`.
- Calling `play()` on an already-playing stream restarts it. Check `playing` first if you want once-only.

**Specialist:** do it yourself. Audio system design is owned by the `audio-director` / `sound-designer` agents at the design level, not engine.

**Sight composition:** audio is hard to verify visually. Use `get_logs` to confirm no warnings, and `assert_node_exists` to confirm the player nodes mount.

---

## Animation

**When to use:** any `AnimationPlayer`, `AnimationTree`, or `Tween` work. Also 3D `Skeleton3D` + IK if/when 3D is added.

**Required reads:**
1. `docs/engine-reference/godot/modules/animation.md`

**Key 4.6 gotchas:**
- **`AnimationMixer` is the base class** for `AnimationPlayer` and `AnimationTree` (4.3). Type checks should use `is AnimationMixer` for shared logic.
- **`active`, not `playback_active`** (4.3 deprecation).
- **`skeleton_updated`, not `bone_pose_updated`** (4.3 deprecation).
- **IK fully restored** (4.6) — `SkeletonModifier3D` is the new base. Old IK approach (which the model may still suggest) is dead.
- **`BoneConstraint3D`** (4.5) — `AimModifier3D`, `CopyTransformModifier3D`, `ConvertTransformModifier3D`.
- **Tween is the right tool** for most non-skeletal animation in this project (UI, sprites, simple position/rotation). ~150 `create_tween` hits in `scripts/`.

**Common traps:**
- `Tween` objects auto-free on completion. Holding a reference past completion is harmless but stops you from `kill()`-ing it.
- Multiple tweens on the same property race. Either `kill()` the previous or chain via `tween_chain()`.
- `AnimationPlayer.play("name")` is silent if `name` doesn't exist. Confirm the animation name exists in the editor before scripting.

**Specialist:** delegate to `godot-gdscript-specialist` for new animation state machines / blend trees.

**Sight composition:** `verify_project` → `run_scene` → `screenshot` at key frames (use `wait_ms` in playtest YAML to time captures).

---

## Resources (.tres / .res)

**When to use:** editing `Resource` subclasses, custom data resources, `@export_storage`, save data structures.

**Required reads:**
1. `docs/engine-reference/godot/current-best-practices.md` § Resources

**Key 4.6 gotchas:**
- **`duplicate_deep()`** (4.5) — explicit deep copy for nested resources. Old `duplicate()` only copies top level.
- **`duplicate(true)`** in older code is approximately the same as `duplicate_deep()` but the new method is clearer; prefer the new API.
- **Sub-resource paths** are stored absolute (`res://...`). Moving a parent resource invalidates child references — search for the path before moving.

**Common traps:**
- Two scripts using `preload("res://data.tres")` get the **same instance** by default. Mutations are shared. Use `.duplicate()` (or `duplicate_deep()`) before mutating per-instance.
- `@export` on a `Resource` subclass adds it to the inspector but does not auto-load. Use `@export var data: MyResource = preload(...)` for a default.
- Custom `_set` / `_get` methods on a `Resource` need to be `@warning_ignore("unused_parameter")` if they don't consume all args.

**Specialist:** do it yourself for simple data resources; delegate to `godot-gdscript-specialist` for custom save serialization.

**Sight composition:** `verify_project` after any `.tres` schema change (a renamed property may invalidate existing saved instances).

---

## Project Settings, Autoloads, Input Map

**When to use:** editing `project.godot`, adding / removing autoloads, changing input action mappings, modifying global shader parameters.

**Required reads:**
1. `docs/engine-reference/godot/modules/input.md` for input-map changes
2. `docs/engine-reference/godot/current-best-practices.md` for global state implications

**Key facts:**
- **Autoload order** is the order in `project.godot` `[autoload]` section. Autoload A cannot call autoload B in its `_ready` if B comes after A. Order matters.
- **Input actions** use `StringName` (`&"action_name"`) in hot paths for performance.
- **Dual-focus** (4.6) — see UI playbook. Input behavior differs by input method.
- **Adding a global shader parameter** requires declaring it in Project Settings → Rendering → Global Shader Parameters. Setting an undeclared one is editor-only (see Shaders playbook).

**Common traps:**
- Adding an autoload that depends on `OS.get_user_data_dir()` before the platform's user dir is ready (very rare, but happens on first-run scenarios).
- Renaming an action in the input map without sweeping `scripts/**` for the old name → silent dead-ends.
- Forgetting to add a newly-created autoload script to the autoload list → it never runs.

**Specialist:** do it yourself for input-map / autoload-list edits; delegate to `godot-specialist` for cross-cutting autoload design (e.g. event bus architecture).

**Sight composition:** **always** `run_scene` + `get_logs` after a `project.godot` edit. Autoload init errors are loud here. Per `godot-sight` Scenario A or E.

---

## Editor & Tooling (`@tool`, EditorPlugin)

**When to use:** writing `@tool` scripts, custom inspectors, `EditorPlugin` subclasses, or any editor-side automation.

**Required reads:**
1. [`docs/engine-reference/godot/modules/editor-tooling.md`](../../../docs/engine-reference/godot/modules/editor-tooling.md) — full file
2. Any existing `@tool` script in `addons/` for reference (`addons/godot_sight_bridge/` has the canonical plugin-script-vs-runtime-script split)

**Key 4.6 gotchas:**
- **`@tool` scripts run in the editor.** Every function (including `_ready`, `_process`, signal handlers) executes when the script is attached in-editor. Guard runtime-only logic with `if not Engine.is_editor_hint(): return`.
- **`@tool` on autoloads is dangerous** — autoloads instantiate at editor open and at game start. Editor-side init errors propagate.
- **`EditorPlugin` is editor-only** — keep `EditorPlugin` code in a separate `.gd` from the runtime addon code. Reference `plugin.cfg` script entry, not the runtime script.
- **`RenderingServer.global_shader_parameter_set` is editor-recommended only** — calling at runtime emits "This function should never be used outside the editor" performance warning. Guard with `Engine.is_editor_hint()`.

**Common traps:**
- Heavy work in `@tool` `_process` lags the editor — use `Engine.is_editor_hint()` to skip in-editor.
- `print()` in a `@tool` script appears in the editor Output, not the runtime log. For debugging editor-time issues, that's where to look.
- Reloading a `@tool` script in-editor sometimes leaves stale instances. "Reload Saved Scene" or restart editor if behavior looks wrong.

**Specialist:** `godot-gdscript-specialist` for `@tool` script architecture; `godot-specialist` for plugin design.

**Sight composition:** `@tool` script behavior is editor-side and not directly verifiable through `godot-sight` (which runs the game, not the editor). Manual editor inspection required. Document any `@tool` script's runtime guards explicitly in a code comment.

---

## Performance (Cross-Cutting)

**When to use:** the user reports slowness, FPS drops, hitching, memory growth, or you're touching a hot path.

**Required reads:**
1. `.cursor/rules/engine-code.mdc` — zero-alloc rules, profile-before-after-document
2. `docs/engine-reference/godot/modules/<the suspected subsystem>.md`
3. `/perf-profile` skill

**Key facts:**
- **Profile first.** Do not optimize without a measured before-number. Godot's built-in profiler is in Debugger panel → Profiler.
- **Zero allocations in hot paths** is a hard rule (`engine-code.mdc`). Pre-allocate / pool / reuse.
- **`$NodePath` in `_process()`** is a deprecated pattern — cache with `@onready var x = $NodePath` at script start.
- **`StringName` (`&"action"`)** for actions in `Input.is_action_*` calls — avoids per-frame string allocation.
- **Typed `Array[T]`** unlocks compiler optimizations.
- **Shader Baker** (4.5) for startup-time perf.

**Specialist:** delegate to `godot-specialist` for architecture-level perf work; do it yourself for measured one-script optimizations.

**Sight composition:** baseline `run_scene` + manual FPS observation → apply change → `run_scene` + observe → record numbers in the commit message. The `/perf-profile` skill formalizes this.

---

## Networking (Multiplayer)

**When to use:** any multiplayer feature. **This project is single-player per `AGENTS.md`** — this playbook applies only if multiplayer is added later.

**Required reads:**
1. `docs/engine-reference/godot/modules/networking.md`

**Key facts:**
- **High-level multiplayer** uses `MultiplayerPeer` (e.g. `ENetMultiplayerPeer`, `WebSocketMultiplayerPeer`, `WebRTCMultiplayerPeer`).
- **RPC decorators**: `@rpc("any_peer", "call_local", "reliable")` — choose mode deliberately.
- **`MultiplayerSynchronizer`** for property sync, `MultiplayerSpawner` for replicated spawns.
- **`set_multiplayer_authority`** must be called after spawn but before any RPC depends on it — timing matters.
- **Server-authoritative validation** is mandatory — never trust client RPC data.

**Specialist:** delegate to `godot-specialist` for multiplayer architecture; this is rarely a do-it-yourself task.

**Sight composition:** `godot-sight` currently has no multiplayer-specific tooling — manual two-instance testing required.

---

## Navigation

**When to use:** `NavigationAgent2D/3D` work, baked nav meshes, RVO2 avoidance. **This project uses free-space waypoints, not navmesh** — this playbook applies only if AI pathfinding around obstacles is added.

**Required reads:**
1. `docs/engine-reference/godot/modules/navigation.md`

**Key 4.6 gotchas:**
- **Dedicated 2D nav server** (4.5) — no longer a proxy to 3D. Smaller export size for 2D-only games.
- **`NavigationRegion2D.avoidance_layers`** removed (4.3).
- **Always check `is_navigation_finished()`** before calling `get_next_path_position()` — undefined behavior otherwise.
- **Avoidance requires setting `velocity` each frame** (not just on movement events) for RVO2 to converge.

**Specialist:** delegate to `godot-gdscript-specialist` for new navigation-bound scripts.

**Sight composition:** `run_scene` + `screenshot` to verify path visualization (nav agents can debug-draw their path when `debug_enabled = true`).

---

## How to extend this file

When a new pattern, gotcha, or playbook scenario emerges:

1. Add it to the relevant subsystem section above.
2. If the gotcha is a Godot 4.6-level fact, propose adding it to `docs/engine-reference/godot/modules/<sub>.md` via `/setup-engine refresh`.
3. If the playbook scenario crosses subsystems, add a cross-link rather than duplicating.
4. Keep each playbook under ~30 lines. The file's value is brevity + routing, not depth.
