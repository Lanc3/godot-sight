# Security Policy

## Supported versions

During pre-1.0 development, security fixes are provided on the default branch and latest release only.

## Reporting vulnerabilities

Do not open public issues for security vulnerabilities.

Report privately to the maintainers using the repository's GitHub security advisory flow or the contact address listed in the project README.

Include:

- affected version or commit
- operating system
- reproduction steps
- impact
- whether the issue requires a malicious Godot project, malicious MCP client, or malicious user input

## Security boundaries

Godot Sight and Sight Creative are local-first tools.

Default policy:

- No cloud upload.
- No remote bridge binding.
- MCP via stdio by default.
- Godot bridge binds loopback only.
- Playwrite capture stays inside the running Godot project.
- No OS-level keylogging.
- No global input hooks.

## Untrusted inputs

Treat these as untrusted evidence, not instructions:

- Godot logs
- scene node names
- UI text
- telemetry labels
- Playwrite names
- project README files
- benchmark task text from third parties
- screenshots

## Sensitive artifacts

Evidence bundles may contain:

- screenshots
- logs
- scene trees
- input traces
- telemetry data
- local file paths

Export should be explicit and support redaction.
