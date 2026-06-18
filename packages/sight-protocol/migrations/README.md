# Schema Migrations

Sight Protocol migrations live here when an artifact contract changes after
publication.

Migration files should be named by source and target schema version, for
example:

```text
sight.design_brief.v1-to-v2.py
```

Each migration must:

- read one artifact
- write the migrated artifact
- preserve the original artifact by default
- include tests with valid and invalid source fixtures
- document any lossy or human-reviewed fields
