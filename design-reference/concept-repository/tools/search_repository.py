#!/usr/bin/env python3
"""Search the Sight Design Knowledge concept repository."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_index(root: Path) -> list[dict[str, Any]]:
    index = load_json(root / "index.json")
    cards = index.get("cards", [])
    if not isinstance(cards, list):
        raise ValueError("index.json must contain a cards array.")
    return cards


def load_card(root: Path, record: dict[str, Any]) -> dict[str, Any]:
    path = root / str(record["path"])
    card = load_json(path)
    card["_path"] = str(path.relative_to(root))
    return card


def search_cards(
    root: Path,
    *,
    card_id: str | None = None,
    category: str | None = None,
    tag: str | None = None,
    query: str | None = None,
) -> list[dict[str, Any]]:
    records = load_index(root)
    matches: list[dict[str, Any]] = []
    for record in records:
        if card_id and record.get("id") != card_id:
            continue
        if category and record.get("category") != category:
            continue
        card = load_card(root, record)
        if tag and not card_has_tag(card, tag):
            continue
        if query and not card_matches_query(card, query):
            continue
        matches.append(summarize_card(card))
    return matches


def card_has_tag(card: dict[str, Any], tag: str) -> bool:
    needle = normalize(tag)
    tag_fields = [
        "card_type",
        "category",
        "operator_family",
        "evidence_tags",
        "godot_sight_checks",
        "telemetry_signals",
        "related_concepts",
        "common_failure_modes",
        "likely_tools",
    ]
    for field in tag_fields:
        value = card.get(field)
        if isinstance(value, str) and normalize(value) == needle:
            return True
        if isinstance(value, list) and any(normalize(str(item)) == needle for item in value):
            return True
    return False


def card_matches_query(card: dict[str, Any], query: str) -> bool:
    needle = normalize(query)
    haystack = " ".join(
        str(card.get(key, ""))
        for key in ("id", "name", "category", "definition")
    )
    return needle in normalize(haystack)


def summarize_card(card: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": card["id"],
        "name": card["name"],
        "card_type": card["card_type"],
        "category": card.get("category") or card.get("operator_family"),
        "path": card["_path"],
        "evidence_requirements": bool(card.get("evidence_requirements")),
        "godot_sight_checks": card.get("godot_sight_checks", []),
        "telemetry_signals": card.get("telemetry_signals", []),
    }


def normalize(value: str) -> str:
    return value.strip().lower().replace("_", "-")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="search_repository.py")
    parser.add_argument("repo", help="Path to design-reference/concept-repository.")
    parser.add_argument("--id", dest="card_id", help="Exact card ID to return.")
    parser.add_argument("--category", help="Exact category to return.")
    parser.add_argument("--tag", help="Tag-like value in evidence tags, checks, telemetry, or relations.")
    parser.add_argument("--query", help="Case-insensitive substring query over ID, name, category, and definition.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.repo)
    matches = search_cards(
        root,
        card_id=args.card_id,
        category=args.category,
        tag=args.tag,
        query=args.query,
    )
    print(json.dumps({"matches": matches, "count": len(matches)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
