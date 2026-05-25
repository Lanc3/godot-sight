# Godot Master — Reference Index

A flat index of every Godot surface the master skill links to. One line per file, organized by surface type. Use this as a directory; use [playbooks.md](playbooks.md) for "what to do when editing X."

---

## 1. Engine Reference Library

Path-pinned, version-pinned Godot 4.6 knowledge. **Always read before suggesting any Godot API.**

Root: `docs/engine-reference/godot/`

| File | Read when… |
|------|-----------|
| [`VERSION.md`](../../../docs/engine-reference/godot/VERSION.md) | Start of any session; confirm engine version + cutoff window |
| [`deprecated-apis.md`](../../../docs/engine-reference/godot/deprecated-apis.md) | Before suggesting **any** Godot API, signal, or pattern |
| [`breaking-changes.md`](../../../docs/engine-reference/godot/breaking-changes.md) | Engine version upgrade; investigating an API that "used to work" |
| [`current-best-practices.md`](../../../docs/engine-reference/godot/current-best-practices.md) | Writing new code in any subsystem — covers post-cutoff additions |
| [`modules/ui.md`](../../../docs/engine-reference/godot/modules/ui.md) | Editing Control nodes, themes, focus, FoldableContainer, localization |
| [`modules/rendering.md`](../../../docs/engine-reference/godot/modules/rendering.md) | Editing shaders, Compositor effects, AA settings, glow, SSR, materials |
| [`modules/physics.md`](../../../docs/engine-reference/godot/modules/physics.md) | 3D physics: Jolt vs GodotPhysics3D, joints, raycasting |
| [`modules/physics-2d.md`](../../../docs/engine-reference/godot/modules/physics-2d.md) | 2D physics: body selection, `move_and_collide` vs `move_and_slide`, `Area2D` overlap signal timing, layer/mask, raycasting |
| [`modules/input.md`](../../../docs/engine-reference/godot/modules/input.md) | Input map, action handling, gamepad, dual-focus behavior |
| [`modules/audio.md`](../../../docs/engine-reference/godot/modules/audio.md) | Audio buses, `AudioStreamPlayer*`, pooling, spatial audio |
| [`modules/animation.md`](../../../docs/engine-reference/godot/modules/animation.md) | `AnimationPlayer` / `AnimationTree` / IK (`SkeletonModifier3D`) |
| [`modules/networking.md`](../../../docs/engine-reference/godot/modules/networking.md) | Multiplayer, RPCs, `MultiplayerSynchronizer`, `SceneMultiplayer` |
| [`modules/navigation.md`](../../../docs/engine-reference/godot/modules/navigation.md) | `NavigationAgent2D/3D`, navmesh, avoidance |
| [`modules/editor-tooling.md`](../../../docs/engine-reference/godot/modules/editor-tooling.md) | `@tool` semantics, `EditorPlugin` lifecycle, `EditorDock` (4.6), plugin/runtime script split, custom inspectors |

Maintenance: see [`docs/engine-reference/README.md`](../../../docs/engine-reference/README.md). Refresh via `/setup-engine refresh`.

---

## 2. Specialist Agent Briefs

Delegate work via the `Task` tool. Include the brief contents in the prompt (per `AGENTS.md` § Subagent Invocation).

Root: `.cursor/agents/godot-*.md`

| Specialist (`subagent_type`) | Brief | Delegate when |
|------------------------------|-------|---------------|
| `godot-specialist` | [`.cursor/agents/godot-specialist.md`](../../agents/godot-specialist.md) | Engine-wide architecture, language-choice (GDScript vs C# vs GDExtension), cross-subsystem decisions |
| `godot-gdscript-specialist` | [`.cursor/agents/godot-gdscript-specialist.md`](../../agents/godot-gdscript-specialist.md) | Non-trivial typed GDScript, signal architecture, state machines, autoload design |
| `godot-shader-specialist` | [`.cursor/agents/godot-shader-specialist.md`](../../agents/godot-shader-specialist.md) | Any non-trivial `.gdshader` (>20 lines, post-processing, custom Compositor) |
| `godot-csharp-specialist` | [`.cursor/agents/godot-csharp-specialist.md`](../../agents/godot-csharp-specialist.md) | C# work — **dormant**; this project is GDScript-only per `AGENTS.md` |
| `godot-gdextension-specialist` | [`.cursor/agents/godot-gdextension-specialist.md`](../../agents/godot-gdextension-specialist.md) | Native code via `godot-cpp` / `gdext-rust` — **dormant**; no native code yet |

Don't delegate one-line edits. Use the boundary table in [SKILL.md § Specialist Delegation](SKILL.md).

---

## 3. Path-Scoped Rules

Cursor auto-applies these rules based on file glob. The agent does **not** need to read them — they activate automatically. Listed here so the master skill can reference their constraints in playbooks.

Root: `.cursor/rules/*.mdc`

| Rule | Glob | What it enforces |
|------|------|------------------|
| [`engine-code.mdc`](../../rules/engine-code.mdc) | `scripts/autoloads/**`, `scripts/systems/**` | Zero allocations in hot paths, thread safety, strict dependency direction, engine-reference lookup before API code |
| [`gameplay-code.mdc`](../../rules/gameplay-code.mdc) | gameplay logic paths | Gameplay coding standards |
| [`shader-code.mdc`](../../rules/shader-code.mdc) | `shaders/**` | Naming conventions, parameter hygiene, performance budgets, cross-platform discipline |
| [`ui-code.mdc`](../../rules/ui-code.mdc) | UI code paths | UI coding standards |
| [`data-files.mdc`](../../rules/data-files.mdc) | data files | Data file authoring |
| [`design-docs.mdc`](../../rules/design-docs.mdc) | design docs | Design document standards |
| [`ai-code.mdc`](../../rules/ai-code.mdc) | AI scripts | AI implementation rules |
| [`narrative.mdc`](../../rules/narrative.mdc) | narrative content | Narrative authoring rules |
| [`network-code.mdc`](../../rules/network-code.mdc) | networking code | Network coding rules (currently dormant) |
| [`prototype-code.mdc`](../../rules/prototype-code.mdc) | prototype scripts | Prototype code standards |
| [`test-standards.mdc`](../../rules/test-standards.mdc) | tests | Test authoring standards |
| [`studio-protocol.mdc`](../../rules/studio-protocol.mdc) | always-applied | Collaboration protocol, studio hierarchy, coordination rules |

---

## 4. Composed Skills (Godot-Specific)

| Skill | Path | Role |
|-------|------|------|
| `godot-sight` | [`.cursor/skills/godot-sight/SKILL.md`](../godot-sight/SKILL.md) | Runtime evidence loop — `verify` → `run` → `see` → `assert` → `stop`. The eyes & hands. |
| `setup-engine` | [`.cursor/skills/setup-engine/SKILL.md`](../setup-engine/SKILL.md) | Pin engine + version; populate / refresh / upgrade `docs/engine-reference/godot/` |

`godot-sight` companions:
- [`godot-sight/reference.md`](../godot-sight/reference.md) — per-tool argument and response shape
- [`godot-sight/playtests.md`](../godot-sight/playtests.md) — YAML grammar and recipes

---

## 5. Studio Workflow Skills (Where Godot Work Plugs In)

These skills are engine-agnostic, but Godot work plugs into them at specific phases. The master skill is invoked from inside these — not as a replacement.

| Skill | Path | When `godot-master` activates inside it |
|-------|------|----------------------------------------|
| `/dev-story` | [`.cursor/skills/dev-story/SKILL.md`](../dev-story/SKILL.md) | At story implementation — read module docs, route to specialist, hand to `godot-sight` Scenario A |
| `/code-review` | [`.cursor/skills/code-review/SKILL.md`](../code-review/SKILL.md) | Reviewing GDScript / scenes — flag any `deprecated-apis.md` left-column entry |
| `/story-done` | [`.cursor/skills/story-done/SKILL.md`](../story-done/SKILL.md) | Final gate — confirm engine version is unchanged; hand to `godot-sight` Scenario F |
| `/story-readiness` | [`.cursor/skills/story-readiness/SKILL.md`](../story-readiness/SKILL.md) | Verify the story references the correct engine version + module docs |
| `/create-architecture` | [`.cursor/skills/create-architecture/SKILL.md`](../create-architecture/SKILL.md) | Read every relevant module doc; delegate to `godot-specialist` |
| `/architecture-decision` | [`.cursor/skills/architecture-decision/SKILL.md`](../architecture-decision/SKILL.md) | ADRs touching Godot must cite the module doc + version |
| `/architecture-review` | [`.cursor/skills/architecture-review/SKILL.md`](../architecture-review/SKILL.md) | Check engine-compatibility across ADRs against `VERSION.md` |
| `/perf-profile` | [`.cursor/skills/perf-profile/SKILL.md`](../perf-profile/SKILL.md) | Hot-path lookup → `modules/<subsystem>.md` + `engine-code.mdc` |
| `/reverse-document` | [`.cursor/skills/reverse-document/SKILL.md`](../reverse-document/SKILL.md) | Sample scripts/scenes/shaders by subsystem using the Knowledge Graph |
| `/setup-engine` | [`.cursor/skills/setup-engine/SKILL.md`](../setup-engine/SKILL.md) | Owner of the engine reference library — refresh / upgrade flows |
| `/onboard` | [`.cursor/skills/onboard/SKILL.md`](../onboard/SKILL.md) | Hand `godot-master` + `godot-sight` to any new contributor first |
| `/adopt` | [`.cursor/skills/adopt/SKILL.md`](../adopt/SKILL.md) | Brownfield audit — confirms engine reference docs exist and are current |
| `/project-stage-detect` | [`.cursor/skills/project-stage-detect/SKILL.md`](../project-stage-detect/SKILL.md) | Detects whether engine setup is complete |

---

## 6. Project-Level References

| Surface | Path | Purpose |
|---------|------|---------|
| Project root agent file | [`AGENTS.md`](../../../AGENTS.md) | Project-pinned engine, layout, coordination, subagent invocation |
| Studio protocol rule | [`.cursor/rules/studio-protocol.mdc`](../../rules/studio-protocol.mdc) | Question→Options→Decision→Draft→Approval protocol |
| Coding standards | `.cursor/docs/coding-standards.md` (referenced from `AGENTS.md`) | General coding standards |
| Coordination rules | `.cursor/docs/coordination-rules.md` (referenced from `AGENTS.md`) | Full coordination & delegation rules |
| Engine reference root README | [`docs/engine-reference/README.md`](../../../docs/engine-reference/README.md) | Why the engine reference library exists, how to maintain |

---

## 7. External Sources (cite from VERSION.md)

Use only when the in-project reference docs are silent or stale. Always prefer in-project docs.

- Official docs (stable): https://docs.godotengine.org/en/stable/
- 4.5 → 4.6 migration: https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.6.html
- 4.4 → 4.5 migration: https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.5.html
- Changelog: https://github.com/godotengine/godot/blob/master/CHANGELOG.md
- 4.6 release notes: https://godotengine.org/releases/4.6/

When you find a discrepancy between official docs and in-project reference docs, surface it to the user and recommend `/setup-engine refresh` — do not hand-edit the reference docs.

---

## 8. MCP Servers

| Server | Purpose | Tools |
|--------|---------|-------|
| `godot-sight` (the key under `mcpServers:` in your MCP client config; some clients prepend a slug) | Drives the Godot Sight supervisor (runtime evidence) | 12 tools — see `godot-sight/reference.md` |

The master skill **calls `godot-sight` tools indirectly** through the `godot-sight` skill — it does not invoke them itself. Keeps the brain / eyes-and-hands separation intact.
