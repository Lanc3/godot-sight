from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml
from jsonschema import Draft202012Validator

ARTIFACT_SUFFIXES = {".json", ".yaml", ".yml"}


class ArtifactValidationError(ValueError):
    """Raised when an artifact cannot be matched to a schema."""


@dataclass(frozen=True)
class ValidationIssue:
    message: str
    path: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"message": self.message, "path": self.path}


@dataclass(frozen=True)
class ValidationResult:
    path: str
    schema_version: str | None
    ok: bool
    issues: tuple[ValidationIssue, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "schema_version": self.schema_version,
            "ok": self.ok,
            "issues": [issue.to_dict() for issue in self.issues],
        }


class SchemaRegistry:
    def __init__(self, schema_dir: str | Path | None = None):
        self.schema_dir = Path(schema_dir) if schema_dir else default_schema_dir()
        self.schemas_by_version = self._load_schemas()

    def validate_file(self, artifact_path: str | Path) -> ValidationResult:
        path = Path(artifact_path)
        try:
            artifact = load_artifact(path)
            if not isinstance(artifact, dict):
                raise ArtifactValidationError("Artifact root must be an object.")
            schema_version = artifact.get("schema_version")
            if not isinstance(schema_version, str):
                raise ArtifactValidationError("Artifact is missing string field `schema_version`.")
            schema = self.schemas_by_version.get(schema_version)
            if schema is None:
                raise ArtifactValidationError(f"No schema registered for `{schema_version}`.")
            validator = Draft202012Validator(schema)
            issues = tuple(
                ValidationIssue(message=error.message, path="/".join(str(part) for part in error.path))
                for error in sorted(validator.iter_errors(artifact), key=lambda item: list(item.path))
            )
            return ValidationResult(str(path), schema_version, not issues, issues)
        except (OSError, json.JSONDecodeError, yaml.YAMLError, ArtifactValidationError) as exc:
            return ValidationResult(str(path), None, False, (ValidationIssue(str(exc)),))

    def _load_schemas(self) -> dict[str, dict[str, Any]]:
        schemas: dict[str, dict[str, Any]] = {}
        for schema_path in sorted(self.schema_dir.glob("*.schema.json")):
            schema = json.loads(schema_path.read_text(encoding="utf8"))
            Draft202012Validator.check_schema(schema)
            schema_version = (
                schema.get("properties", {})
                .get("schema_version", {})
                .get("const")
            )
            if not isinstance(schema_version, str):
                raise ArtifactValidationError(f"Schema {schema_path} has no schema_version const.")
            schemas[schema_version] = schema
        if not schemas:
            raise ArtifactValidationError(f"No schemas found in {self.schema_dir}.")
        return schemas


def validate_paths(paths: Iterable[str | Path], schema_dir: str | Path | None = None) -> list[ValidationResult]:
    registry = SchemaRegistry(schema_dir)
    results: list[ValidationResult] = []
    for artifact_path in iter_artifact_paths(paths):
        results.append(registry.validate_file(artifact_path))
    return results


def iter_artifact_paths(paths: Iterable[str | Path]) -> list[Path]:
    artifact_paths: list[Path] = []
    for raw_path in paths:
        path = Path(raw_path)
        if path.is_dir():
            artifact_paths.extend(
                child
                for child in sorted(path.rglob("*"))
                if child.is_file() and child.suffix.lower() in ARTIFACT_SUFFIXES
            )
        elif path.is_file() and path.suffix.lower() in ARTIFACT_SUFFIXES:
            artifact_paths.append(path)
    return artifact_paths


def load_artifact(path: Path) -> Any:
    text = path.read_text(encoding="utf8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    return yaml.safe_load(text)


def default_schema_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "schemas"
