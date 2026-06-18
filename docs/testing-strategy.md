# Testing Strategy

## Unit tests

```text
schema validation
artifact read/write
artifact migration
concept scoring
frontier selection
experiment compilation
telemetry parsing
evidence analysis
error taxonomy
```

## Integration tests

```text
creative session from brief to experiment
experiment compile to playtest YAML
Godot Sight run on minimal project
failed verify fixture
failed playtest fixture
Playwrite replay fixture
report latest fixture
dirty git project fixture
```

## MCP contract tests

```text
tools/list exposes expected schemas
missing args return structured errors
invalid args fail validation
successful tools return structured content
errors include suggested next tools
timeouts are mapped
artifact paths are returned
```

## Security tests

```text
path traversal
malicious project path
malicious artifact contents
prompt injection in logs
prompt injection in node names
stale process / port reuse
local-only binding
secret redaction fixtures
```

## Golden fixtures

Store under:

```text
packages/sight-protocol/tests/fixtures/
packages/creative-supervisor/tests/fixtures/
packages/sight-bench/tests/fixtures/
```

## Rule

No public schema, tool, or artifact writer should ship without tests.
