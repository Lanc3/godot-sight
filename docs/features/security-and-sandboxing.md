# Security and Sandboxing

This tool controls local processes and game runtime state. Default security matters.

## Rules

- Bind bridge only to `127.0.0.1` by default.
- Do not expose arbitrary shell execution through MCP.
- Do not allow socket clients to call arbitrary node methods by default.
- Allow node method calls only through explicit allowlists in future versions.
- Store traces inside project-local `.godot_sight/`.
- Never upload screenshots, logs, or code externally.
- Redact obvious secrets from logs where possible.

## Dangerous Features Requiring Opt-In

- remote network bridge
- arbitrary method calls
- arbitrary property mutation
- shell command execution
- opening external URLs
