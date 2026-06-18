# Sight Protocol

Sight Protocol contains schemas, migrations, validators, fixtures, and examples for Sight Creative artifacts.

## Responsibilities

- Define artifact contracts.
- Validate artifacts.
- Migrate artifacts between schema versions.
- Provide example artifacts for docs and tests.

## CLI

```text
sight-protocol validate <file>
```

`validate` accepts files or directories. Directories are searched recursively
for `.json`, `.yaml`, and `.yml` artifacts. The validator reads each artifact's
`schema_version` field and selects the matching schema from `schemas/`.

```bash
sight-protocol validate examples/
python -m sight_protocol validate examples/
```

## Planned CLI

```text
sight-protocol migrate <file> --to <schema-version>
sight-protocol doctor <project>
sight-protocol diff <old> <new>
```

## Schema directory

```text
schemas/
examples/
migrations/
tests/fixtures/
```

## Rule

Every tool that writes an artifact must validate it against Sight Protocol before returning success.
