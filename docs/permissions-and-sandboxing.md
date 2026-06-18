# Permissions and Sandboxing

## Default write permissions

Sight Creative tools may write only:

```text
/design/
/playtests/
/.godot_sight/
```

## Requires explicit approval or coding-agent edit path

```text
res:// production game files
project.godot
addons/
external directories
network operations
deleting evidence
exporting evidence bundles
running arbitrary shell commands
```

## Path validation

Every write path must be normalized and checked against allowed roots.

Reject:

```text
../ traversal
absolute paths outside project
symlink escapes when detectable
empty project path
home directory as project root
```

## Runtime safety

- Always stop managed Godot processes after experiment runs.
- Detect stale runtime state.
- Do not bind bridge remotely by default.
- Use tool timeouts.
