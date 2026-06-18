# Repository Layout

Target production layout:

```text
godot-sight/
├── README.md
├── LICENSE
├── SECURITY.md
├── CONTRIBUTING.md
├── GOVERNANCE.md
├── ROADMAP.md
├── CODEX_HANDOFF.md
├── AGENTS.md
├── .codex/
│   └── config.toml.example
│
├── packages/
│   ├── supervisor/                  # existing Python runtime supervisor
│   ├── mcp-server/                  # existing Godot Sight MCP wrapper
│   ├── godot-addon/                 # existing Godot bridge addon
│   ├── sight-protocol/              # NEW schemas, migrations, validators
│   ├── creative-supervisor/         # NEW workflow engine
│   ├── creative-mcp-server/         # NEW MCP wrapper
│   ├── sight-bench/                 # NEW benchmarks and graders
│   └── sight-studio/                # NEW local review UI
│
├── skills/
│   ├── game-creative-loop/
│   ├── mda-evidence-review/
│   ├── reframe-design/
│   └── game-ui-friction-audit/
│
├── templates/
│   ├── AGENTS.md
│   ├── codex.config.toml
│   ├── cursor.mcp.json
│   └── creative-project/
│
├── design-reference/
│   └── pattern-library/
│       ├── mechanics/
│       ├── ui/
│       ├── loops/
│       └── failure-modes/
│
├── docs/
│   ├── architecture.md
│   ├── artifact-protocol.md
│   ├── build-plan.md
│   ├── telemetry.md
│   ├── security-threat-model.md
│   └── ...
│
└── examples/
    └── creative-dash-demo/
```

## Layout rule

Do not put creative workflow logic in `packages/mcp-server/`. That package should remain a Godot Sight runtime evidence adapter.

Do not put protocol schemas inside `creative-supervisor`. Schemas belong in `packages/sight-protocol/` so other tools can consume them.
