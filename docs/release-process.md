# Release Process

## Versioning

Use semantic versioning once public APIs stabilize.

Pre-1.0 releases may change rapidly, but schema changes must still include migration notes.

## Release artifacts

Each release should include:

- GitHub release notes
- changelog
- npm packages
- PyPI packages
- checksums
- SBOM
- provenance/attestation where practical

## Checklist

```text
[ ] all tests pass
[ ] schemas validate examples
[ ] docs updated
[ ] changelog updated
[ ] security notes reviewed
[ ] package versions bumped
[ ] release artifacts generated
[ ] checksums generated
```
