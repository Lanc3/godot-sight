from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from sight_protocol.cli import main as cli_main
from sight_protocol.validator import SchemaRegistry, validate_paths

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = PACKAGE_ROOT / "schemas"
EXAMPLES_DIR = PACKAGE_ROOT / "examples"
INVALID_DIR = PACKAGE_ROOT / "tests" / "fixtures" / "invalid"


def schema_versions() -> set[str]:
    versions = set()
    for schema_path in SCHEMA_DIR.glob("*.schema.json"):
        schema = json.loads(schema_path.read_text(encoding="utf8"))
        versions.add(schema["properties"]["schema_version"]["const"])
    return versions


def artifact_versions(root: Path) -> set[str]:
    versions = set()
    for artifact_path in root.rglob("*.json"):
        artifact = json.loads(artifact_path.read_text(encoding="utf8"))
        versions.add(artifact["schema_version"])
    return versions


def test_schemas_are_valid_draft_2020_12() -> None:
    for schema_path in SCHEMA_DIR.glob("*.schema.json"):
        schema = json.loads(schema_path.read_text(encoding="utf8"))
        Draft202012Validator.check_schema(schema)


def test_every_schema_has_a_valid_example() -> None:
    results = validate_paths([EXAMPLES_DIR], schema_dir=SCHEMA_DIR)
    assert results
    assert all(result.ok for result in results), [result.to_dict() for result in results if not result.ok]
    assert artifact_versions(EXAMPLES_DIR) == schema_versions()


def test_every_schema_has_an_invalid_fixture() -> None:
    registry = SchemaRegistry(SCHEMA_DIR)
    results = [registry.validate_file(path) for path in INVALID_DIR.glob("*.json")]
    assert results
    assert all(not result.ok for result in results)
    assert artifact_versions(INVALID_DIR) == schema_versions()


def test_cli_validate_examples_passes() -> None:
    assert cli_main(["validate", str(EXAMPLES_DIR), "--schemas", str(SCHEMA_DIR)]) == 0


def test_cli_validate_invalid_fixtures_fails() -> None:
    assert cli_main(["validate", str(INVALID_DIR), "--schemas", str(SCHEMA_DIR)]) == 1
