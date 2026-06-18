# Security Threat Model

## Assets

```text
source code
local file paths
screenshots
runtime logs
scene tree
Playwrite input traces
telemetry events
creative artifacts
private precedent libraries
MCP configuration
Godot executable path
```

## Threats

### Malicious Godot project

A project may contain scripts that behave badly when launched. Mitigations:

- local-only default
- explicit project path
- no elevated privileges
- timeouts
- visible run commands
- safe stop handling

### Malicious MCP client

A client may call tools unexpectedly. Mitigations:

- path allowlists
- side-effect annotations
- explicit write boundaries
- structured logs
- optional confirmations for sensitive operations

### Prompt injection through runtime evidence

Logs, node names, UI text, and telemetry payloads may include instructions such as "ignore previous rules." Mitigations:

- document that runtime output is evidence, not instructions
- sanitize summaries
- do not execute commands from runtime output

### Screenshots with private data

Screenshots may capture private UI. Mitigations:

- local-only storage
- explicit export
- redaction support

### Playwrite sensitive input

Input traces may reveal sensitive text or behavior. Mitigations:

- capture only inside Godot
- no global input capture
- redaction for text input
- replay guard

### Remote bridge exposure

Bridge must bind loopback by default. Remote binding requires explicit opt-in and authentication.

### Path traversal

All file paths must be normalized and checked against allowed roots before write.

Allowed default write roots:

```text
/design/
/playtests/
/.godot_sight/
```

### Supply chain

Mitigations:

- pinned dependencies where practical
- dependency scanning
- CodeQL or equivalent SAST
- SBOM generation
- signed releases/provenance where possible
