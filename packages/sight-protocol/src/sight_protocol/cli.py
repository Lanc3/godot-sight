from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .validator import ValidationResult, default_schema_dir, validate_paths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sight-protocol")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate artifact files or directories.")
    validate.add_argument("paths", nargs="+", help="Artifact file or directory paths.")
    validate.add_argument(
        "--schemas",
        default=str(default_schema_dir()),
        help="Directory containing Sight Protocol JSON schemas.",
    )
    validate.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "validate":
        results = validate_paths(args.paths, schema_dir=Path(args.schemas))
        if args.json:
            print(json.dumps([result.to_dict() for result in results], indent=2, sort_keys=True))
        else:
            print_validation_results(results)
        return 0 if results and all(result.ok for result in results) else 1
    raise AssertionError(f"Unhandled command: {args.command}")


def print_validation_results(results: list[ValidationResult]) -> None:
    if not results:
        print("No artifact files found.")
        return
    for result in results:
        if result.ok:
            print(f"OK {result.path}")
            continue
        print(f"FAIL {result.path}")
        for issue in result.issues:
            print(f"  - {issue.message}")


def console_main() -> int:
    return main()
