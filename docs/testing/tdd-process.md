# TDD Process

This project must be built through vertical-slice TDD.

## Loop

For each slice:

1. Write a failing test.
2. Run the test.
3. Confirm it fails because the behavior does not exist.
4. Implement the smallest production-quality behavior.
5. Run the test again.
6. Refactor.
7. Run the full relevant test group.
8. Update docs.
9. Update `STATUS.md`.

## Test Types

Use these layers:

```text
unit tests
contract tests
CLI tests
integration tests
Godot fixture tests
MCP tool tests
end-to-end tests
```

## Required Evidence

Every completed slice must record:

```text
test command
result
important output
manual verification if needed
```

## Do Not

Do not build large untested abstractions.

Do not skip tests because Godot is inconvenient.

Do not mark visual/runtime functionality complete from static tests alone.

Do not hide flaky tests. Fix or quarantine them with a clear issue in `STATUS.md`.
