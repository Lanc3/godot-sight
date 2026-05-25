# Contributing to Godot Sight

Thanks for considering a contribution. This project has three loosely-coupled
parts that can be improved independently — pick the one closest to your use
case.

## Project parts

| Part | What it is | Best contribution shape |
|------|------------|-------------------------|
| `packages/supervisor/` | Python CLI + process supervisor that launches Godot, reads logs, and talks to the bridge | New CLI subcommands, additional tests, cross-platform fixes |
| `packages/mcp-server/` | TypeScript MCP server exposing the supervisor as 12 MCP tools | Tool schema fixes, additional MCP transports, better error handling |
| `packages/godot-addon/` | Godot bridge addon listening on `127.0.0.1:8765` | New bridge endpoints, broader playtest step kinds, perf optimizations |
| `cursor-skills/` | Cursor skills, agent briefs, and path-scoped rules | New playbook entries, more scenario coverage, additional engine docs |
| `engine-reference/` | Version-pinned Godot 4.x quick references | Refresh "Last verified" dates, new modules, new gotchas |

## Before you start

- **Open an issue first** for non-trivial work. Describe the problem, the
  proposed change, and any cross-package implications.
- **One concern per PR.** Don't bundle a supervisor change with a Cursor skill
  rewrite.
- **Follow the existing structure.** Each MCP tool is a thin wrapper around a
  supervisor subcommand. Each Cursor skill follows the format of
  `cursor-skills/skills/godot-master/SKILL.md`.

## Development setup

See the root `README.md` § "Setup" for the install instructions. To work
on this repo specifically:

```bash
git clone <repo-url> godot-sight
cd godot-sight

# Install Node deps
npm install

# Install supervisor in editable mode (so CLI changes take effect immediately)
python -m pip install -e packages/supervisor

# Run the full test matrix
npm test --workspace packages/mcp-server
python -m pytest packages/supervisor/tests
```

## Tests

| Layer | Command | Where tests live |
|-------|---------|------------------|
| Supervisor (Python) | `python -m pytest packages/supervisor/tests` | `packages/supervisor/tests/test_*.py` |
| MCP server (Node) | `npm test --workspace packages/mcp-server` | `packages/mcp-server/test/*.test.js` |
| Cursor skills | manual smoke test in `cursor-skills/skills/godot-master/SKILL.md` § Smoke test | n/a |
| Engine reference | manual review against the cited Godot docs URLs | n/a |

**Don't merge if tests are red.** Use `npm test --workspaces` from the repo root
to run the JS suite. Python tests are independent.

## Coding standards

### Python (supervisor)

- Python 3.11+ language features OK
- Type hints on all public functions
- All CLI subcommands must support `--json` output for MCP consumption
- All public functions tested in `tests/test_<module>.py`
- Use `pathlib.Path`, not `os.path`
- Process management via `subprocess.Popen` with timeouts — never block forever

### TypeScript / JavaScript (MCP server)

- Plain ES modules (`.js` with `"type": "module"` in `package.json`)
- One file per concern: `tools.js` (definitions), `server.js` (transport)
- Each tool's argument schema is strict — `additionalProperties: false`
- Tests in `test/` use Node's built-in test runner (`node --test`)

### GDScript (bridge addon)

- Static typing required — `var x: int = 0`, not `var x = 0`
- `class_name` only when the script is meant to be referenced as a type
- Editor-side code lives in `*_plugin.gd` (`@tool extends EditorPlugin`)
- Runtime code lives in the addon's main `.gd` file (no `@tool`)
- Guard editor-only code with `Engine.is_editor_hint()`

### Cursor skills

- Frontmatter must include `name`, `description`, `argument-hint`,
  `user-invocable`, `allowed-tools`
- `description` lists proactive triggers so the agent auto-activates the skill
- Long skills split into `SKILL.md` + `reference.md` + `playbooks.md` /
  `playtests.md`
- All linked paths must resolve from the skill's directory
- "Last verified" date in any skill that references engine-specific facts

### Engine reference docs

- ≤150 lines per module (context budget)
- "Last verified: YYYY-MM-DD" header on every file
- Every claim cites either an official Godot docs URL, a Godot GitHub issue/PR,
  or a release notes URL
- Only document things that **differ from the LLM's training data** (the docs
  are a knowledge gap-filler, not a tutorial)

## Submitting a PR

1. Branch off `main`.
2. Make the change. Run the test matrix locally.
3. Update `CHANGELOG.md` under `## [Unreleased]`.
4. Open a PR with:
   - Clear title describing the change
   - Linked issue (`Closes #123`)
   - Test plan (what you ran, what passed)
   - Cross-package impact (if any)
5. CI must be green before merge (when CI is in place).

## Reporting issues

When reporting a bug, please include:

- **Component** — supervisor / MCP server / addon / Cursor skill / engine ref
- **Reproduction** — exact commands or steps
- **Expected vs actual** — what should have happened
- **Environment** — OS, Python version, Node version, Godot version
- **Logs** — `godot-sight --json` output if relevant, or the MCP client's error

## Code of conduct

Be excellent to each other. No harassment, no discrimination, no bad-faith
arguments. The maintainers reserve the right to remove comments, close issues,
or block contributors who do not comply.

## License

By contributing you agree that your contribution will be released under the
project's MIT license (see `LICENSE`).
