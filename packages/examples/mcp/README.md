# MCP Client Configuration Examples

Two starting-point configs for connecting an MCP client to the Godot Sight server.

## Files

| File | Client | Place at |
|------|--------|----------|
| `cursor.mcp.json` | [Cursor](https://cursor.com) | `<your-project>/.cursor/mcp.json` |
| `codex.mcp.json` | [Codex CLI](https://github.com/openai/codex) | wherever your Codex client reads MCP configs |

Both files use the same shape — the MCP protocol is client-agnostic. Pick whichever your tooling uses, copy it, and edit the placeholder paths.

## Placeholders to replace

| Placeholder | Replace with | How to find |
|-------------|--------------|-------------|
| `<PATH_TO_REPO>/packages/mcp-server/src/server.js` | Absolute path to this repo's `packages/mcp-server/src/server.js` | After `git clone`, run `pwd` (Unix) or `(Get-Location).Path` (PowerShell) at repo root and append `/packages/mcp-server/src/server.js` |
| `GODOT_SIGHT_SUPERVISOR: "godot-sight"` | Path to the `godot-sight` CLI **only if it is not on PATH** | After `pip install -e packages/supervisor`, run `which godot-sight` (Unix) or `Get-Command godot-sight` (PowerShell). Leave as `"godot-sight"` if PATH is set up correctly. |
| `<PATH_TO_GODOT_BINARY>` | Absolute path to your Godot 4.x binary | Wherever you keep `Godot_v4.6.x.exe` / `Godot_v4.6.x.x86_64` / `Godot.app` |

## Example (Windows)

```json
{
  "mcpServers": {
    "godot-sight": {
      "command": "node",
      "args": [
        "C:\\dev\\godot-sight\\packages\\mcp-server\\src\\server.js"
      ],
      "env": {
        "GODOT_SIGHT_SUPERVISOR": "C:\\Users\\you\\.local\\bin\\godot-sight.exe",
        "GODOT_SIGHT_GODOT_PATH": "C:\\Tools\\Godot_v4.6.exe"
      }
    }
  }
}
```

## Example (macOS / Linux)

```json
{
  "mcpServers": {
    "godot-sight": {
      "command": "node",
      "args": [
        "/Users/you/dev/godot-sight/packages/mcp-server/src/server.js"
      ],
      "env": {
        "GODOT_SIGHT_SUPERVISOR": "godot-sight",
        "GODOT_SIGHT_GODOT_PATH": "/Applications/Godot.app/Contents/MacOS/Godot"
      }
    }
  }
}
```

After saving the config, restart your MCP client so it reloads the stdio transport.

## Verification

Once connected, run from inside your MCP client:

```
godot_sight_doctor
```

It should return a `status: ok` (or list missing prerequisites). Full troubleshooting guide in the repo root `README.md`.
