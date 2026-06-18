# Governance

## Maintainer model

The project is maintained by designated maintainers. Maintainers review changes for:

- architecture boundaries
- security
- schema compatibility
- test coverage
- documentation quality
- user impact

## Decision process

Major changes should use Architecture Decision Records under:

```text
docs/adr/
```

## Release authority

Only maintainers may cut official releases.

## Security issues

Security issues follow `SECURITY.md`.

## Plugin policy

Plugins must declare permissions and must not gain default access to private evidence or project files.
