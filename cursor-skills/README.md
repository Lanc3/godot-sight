# Cursor Skills for Godot Sight

This directory contains everything you need to drop into a Cursor project to
get **proactive, automatic, version-aware Godot development** with Godot Sight.

> If you don't use Cursor: the runtime system in `../packages/` works with any
> MCP-compatible client. The skills here are Cursor-specific because they use
> Cursor's skills system. The *patterns* (auto-trigger, proactive loops,
> decision trees) transfer to any framework.

---

## What's in this folder

```
cursor-skills/
├── README.md                  ← you are here
├── skills/
│   ├── godot-master/          ← the brain — engine knowledge router
│   │   ├── SKILL.md
│   │   ├── reference.md
│   │   └── playbooks.md
│   ├── godot-sight/           ← the eyes & hands — runtime verification loop
│   │   ├── SKILL.md
│   │   ├── reference.md
│   │   └── playtests.md
│   └── player-writer/         ← guided Playwrite capture/replay/promotion flow
│       ├── SKILL.md
│       └── smoke.md
├── agents/                    ← 5 Godot specialist agent briefs
│   ├── godot-specialist.md
│   ├── godot-gdscript-specialist.md
│   ├── godot-shader-specialist.md
│   ├── godot-csharp-specialist.md         (dormant until C# is used)
│   └── godot-gdextension-specialist.md    (dormant until native code is used)
└── rules/                     ← 4 path-scoped coding standards
    ├── engine-code.mdc
    ├── gameplay-code.mdc
    ├── shader-code.mdc
    └── ui-code.mdc
```

---

## How the pieces fit

```
You edit  ┌──────────┐    auto-triggers   ┌───────────────┐
a .gd  ──►│ Cursor   │ ─────────────────► │ godot-master  │
file      │ agent    │                     │ (the brain)   │
          └──────────┘                     └───────┬───────┘
                                                   │ reads
                                                   ▼
                                          ┌────────────────────┐
                                          │ docs/engine-       │
                                          │ reference/godot/   │
                                          │ + .cursor/agents/  │
                                          │ + .cursor/rules/   │
                                          └────────┬───────────┘
                                                   │ then delegates to
                                                   ▼
                                          ┌────────────────────┐
                                          │ godot-sight        │
                                          │ (eyes & hands)     │  ──► MCP tools ──► Godot
                                          └────────────────────┘
```

`godot-master` triggers first → looks up the right docs and rules → routes the
work to the right specialist if needed → hands off to `godot-sight` to verify
the change actually works in the running game.

---

## Installation

### Prerequisites

You need the Godot Sight runtime system installed and the MCP server connected.
See `../README.md` § Setup. Confirm `godot_sight_doctor` returns
`status: ok` in your Cursor session **before** installing the skills.

### Install (5 minutes)

These commands assume you're in the repo root (`godot-sight/`) and your Cursor
project is at `/path/to/your/project/`.

#### 1. Copy the skills

```bash
# Unix / macOS
mkdir -p /path/to/your/project/.cursor/skills
cp -r cursor-skills/skills/godot-master  /path/to/your/project/.cursor/skills/
cp -r cursor-skills/skills/godot-sight   /path/to/your/project/.cursor/skills/
cp -r cursor-skills/skills/player-writer /path/to/your/project/.cursor/skills/

# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "C:\path\to\your\project\.cursor\skills" | Out-Null
Copy-Item -Recurse cursor-skills\skills\godot-master "C:\path\to\your\project\.cursor\skills\"
Copy-Item -Recurse cursor-skills\skills\godot-sight  "C:\path\to\your\project\.cursor\skills\"
Copy-Item -Recurse cursor-skills\skills\player-writer "C:\path\to\your\project\.cursor\skills\"
```

#### 2. Copy the specialist agent briefs

```bash
# Unix / macOS
mkdir -p /path/to/your/project/.cursor/agents
cp cursor-skills/agents/godot-*.md /path/to/your/project/.cursor/agents/

# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "C:\path\to\your\project\.cursor\agents" | Out-Null
Copy-Item cursor-skills\agents\godot-*.md "C:\path\to\your\project\.cursor\agents\"
```

#### 3. Copy the path-scoped rules

```bash
# Unix / macOS
mkdir -p /path/to/your/project/.cursor/rules
cp cursor-skills/rules/*.mdc /path/to/your/project/.cursor/rules/

# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "C:\path\to\your\project\.cursor\rules" | Out-Null
Copy-Item cursor-skills\rules\*.mdc "C:\path\to\your\project\.cursor\rules\"
```

#### 4. Copy the engine reference library

The skills' relative path links (`../../../docs/engine-reference/godot/…`)
assume the engine reference lives at `<project>/docs/engine-reference/godot/`.

```bash
# Unix / macOS
mkdir -p /path/to/your/project/docs/engine-reference
cp -r engine-reference/godot /path/to/your/project/docs/engine-reference/
cp engine-reference/README.md /path/to/your/project/docs/engine-reference/

# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "C:\path\to\your\project\docs\engine-reference" | Out-Null
Copy-Item -Recurse engine-reference\godot "C:\path\to\your\project\docs\engine-reference\"
Copy-Item engine-reference\README.md       "C:\path\to\your\project\docs\engine-reference\"
```

#### 5. Restart Cursor

The skills are loaded at session start. After copying, close and reopen Cursor
(or use the **Cursor → Restart** command).

---

## Verification

After Cursor restarts:

### Test 1 — Skill discovery

In a fresh Cursor chat, type:

```
/godot-master
```

Cursor should auto-complete the slash command and show the skill's `argument-hint`
options. If it doesn't, the skill file isn't in the expected location — re-check
the install paths above.

### Test 2 — Auto-trigger

Open any `.gd` file in your Cursor workspace. Ask:

> "Add a comment to this function explaining what it does."

The agent should:
1. Auto-consult `docs/engine-reference/godot/VERSION.md` (the engine version).
2. Apply the engine-code or gameplay-code rule (depending on file path).
3. Make the edit.

If the agent silently makes the edit without consulting any references, the
skills aren't auto-triggering. Check that `.cursor/skills/godot-master/SKILL.md`
has its frontmatter intact (especially the `description` field with all the
proactive triggers).

### Test 3 — Sight composition

Ask:

> "Run the main scene and screenshot it."

The agent should call `godot_sight_run_scene` → wait → `godot_sight_screenshot`
→ `godot_sight_stop`. If MCP tools aren't visible to the agent, your MCP server
isn't wired up correctly — see `../README.md` § Setup.

### Test 4 — Player Writer smoke

In a fresh Cursor chat, type:

```
/player-writer
```

Cursor should auto-complete the slash command. Follow
`cursor-skills/skills/player-writer/smoke.md` to verify the full Playwrite Capture,
Replay Guard, Checkpoint Selection, and Wrapper Playtest promotion flow.

---

## What each piece does

### `skills/godot-master/`

The **brain**. Routes the agent to the right reference doc, specialist agent
brief, or path-scoped rule **before** the agent suggests any Godot API.

- `SKILL.md` — main skill: core loop, proactive triggers, decision matrix,
  subsystem routing, specialist delegation, anti-patterns, maintenance schedule
- `reference.md` — flat index of every Godot surface in the project
- `playbooks.md` — 14 per-subsystem playbooks (GDScript, shaders, scenes, UI,
  physics 2D, physics 3D, audio, animation, resources, autoloads, editor &
  tooling, performance, networking, navigation)

Auto-triggers on any Godot file edit. Slash command: `/godot-master`.

### `skills/godot-sight/`

The **eyes and hands**. Drives the 12 Godot Sight MCP tools as a runtime
verification loop.

- `SKILL.md` — main skill: core loop (verify→run→see→assert→stop), 7 scenario
  playbooks (new feature, visual bug, script bug, UI polish, refactor,
  pre-commit, regression), decision tree, anti-patterns
- `reference.md` — full per-tool argument and response shape
- `playtests.md` — playtest YAML grammar and recipes

Auto-triggers when code is being authored, refactored, debugged, or reviewed.
Slash command: `/godot-sight`.

### `skills/player-writer/`

The guided Playwrite workflow. It uses Structured Confirmations to help the user
capture a Draft Playwrite, replay it with a Replay Guard, choose Evidence
Checkpoints, and optionally promote the result into a Wrapper Playtest.

- `SKILL.md` — main slash-command skill for `/player-writer`
- `smoke.md` — manual smoke procedure for capture, replay, and promotion

User-invocable slash command: `/player-writer`.

### `agents/godot-*.md`

Five specialist agent briefs the master skill delegates to:

| Brief | Subagent type | When invoked |
|-------|---------------|--------------|
| `godot-specialist` | `godot-specialist` | Engine-wide architecture, GDScript vs C# vs GDExtension decisions |
| `godot-gdscript-specialist` | `godot-gdscript-specialist` | Non-trivial typed GDScript, signals, state machines, autoload design |
| `godot-shader-specialist` | `godot-shader-specialist` | Any non-trivial `.gdshader`, post-processing, custom Compositor |
| `godot-csharp-specialist` | `godot-csharp-specialist` | C# work (dormant if you don't use C#) |
| `godot-gdextension-specialist` | `godot-gdextension-specialist` | Native code via `godot-cpp` / `gdext-rust` |

The master skill spawns these via Cursor's `Task` tool when a job is large
enough to warrant delegation.

### `rules/*.mdc`

Cursor automatically applies these based on file globs:

| Rule | Glob | What it enforces |
|------|------|------------------|
| `engine-code.mdc` | `scripts/autoloads/**`, `scripts/systems/**` | Zero-alloc hot paths, thread safety, engine-reference lookup before API code |
| `gameplay-code.mdc` | gameplay paths | Gameplay coding standards |
| `shader-code.mdc` | `shaders/**` | Naming, parameter hygiene, performance budgets, cross-platform discipline |
| `ui-code.mdc` | UI paths | UI coding standards |

Globs may need adjustment for your project layout. See the `globs:` line in
the frontmatter of each `.mdc` file.

---

## Customizing for your project

### Different code layout?

The default rules assume the [CCGS](https://github.com/aaronstang/Claude-Code-Game-Studios-agent-skills-system)
project layout (`scripts/`, `shaders/`, etc.). If your project uses different
paths (e.g. `src/`), edit the `globs:` lines in each `.mdc` file.

### Different engine version?

The engine reference library is pinned to Godot 4.6. If you're on a different
version:

1. Open `docs/engine-reference/godot/VERSION.md` in your project.
2. Update the version + verification date.
3. Audit `breaking-changes.md` and `deprecated-apis.md` for entries that no
   longer apply.

Or, if you have the CCGS template installed, run `/setup-engine refresh`.

### Different conventions?

All four files (skills, agents, rules, engine reference) are plain markdown.
Edit freely. The system is designed to be **forked + customized**, not
**imported + treated as immutable**.

---

## Uninstall

Delete the four directories you copied:

```bash
rm -rf /path/to/your/project/.cursor/skills/godot-master
rm -rf /path/to/your/project/.cursor/skills/godot-sight
rm -rf /path/to/your/project/.cursor/skills/player-writer
rm /path/to/your/project/.cursor/agents/godot-*.md
rm /path/to/your/project/.cursor/rules/{engine-code,gameplay-code,shader-code,ui-code}.mdc
rm -rf /path/to/your/project/docs/engine-reference/godot
```

The MCP server / supervisor / bridge addon are unaffected — they're separate.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `/godot-master` slash command not appearing | Skill file not in `.cursor/skills/godot-master/` | Re-check path; restart Cursor |
| Skill auto-trigger not firing | `description` field stripped from frontmatter, or skill is disabled | Re-copy from this repo; check Cursor's skill panel |
| Specialist briefs not loaded when delegated | Files not in `.cursor/agents/` | Re-copy from `cursor-skills/agents/` |
| Path-scoped rules not auto-applying | Glob in `.mdc` doesn't match your project layout | Edit the `globs:` line in the rule |
| Skills reference engine docs but `docs/engine-reference/godot/` is missing | Step 4 of install skipped | Copy `engine-reference/godot/` into your project's `docs/engine-reference/` |

For deeper issues, the skill files have detailed comments in their
frontmatter `description` fields explaining what triggers them.

---

## License

MIT (same as the parent repo) — see `../LICENSE`.
