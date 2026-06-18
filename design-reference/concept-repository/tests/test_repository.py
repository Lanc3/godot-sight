from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import search_repository
import validate_repository


def cards() -> list[dict]:
    return [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((ROOT / "cards").rglob("*.json"))
    ]


def test_all_cards_validate() -> None:
    assert validate_repository.main(str(ROOT)) == 0


def test_ids_are_unique() -> None:
    ids = [card["id"] for card in cards()]
    assert len(ids) == 200
    assert len(ids) == len(set(ids))


def test_source_refs_exist() -> None:
    registry = json.loads((ROOT / "sources" / "source-registry.json").read_text(encoding="utf-8"))
    source_ids = {source["id"] for source in registry["sources"]}
    for card in cards():
        assert card["source_refs"]
        for ref in card["source_refs"]:
            assert ref["source_id"] in source_ids


def test_every_card_has_evidence_hooks() -> None:
    for card in cards():
        if card["card_type"] == "evidence_hook":
            assert card["instrumentation_guidance"]
            assert card["playtest_steps"]
            assert card["godot_sight_checks"]
        elif card["card_type"] == "creative_operator":
            assert card["evidence_requirements"]
            assert card["likely_tools"]
        else:
            assert card["evidence_requirements"]
            assert card["godot_sight_checks"]
        assert card["telemetry_signals"]


def test_failure_modes_exist_where_applicable() -> None:
    for card in cards():
        if card["card_type"] in {"concept", "pattern"}:
            assert card["common_failure_modes"]
        if card["card_type"] == "creative_operator":
            assert card["risks"]
        if card["card_type"] == "failure_mode":
            assert card["symptoms"]


def test_search_by_id_category_and_tag() -> None:
    by_id = search_repository.search_cards(ROOT, card_id="concept.agency")
    assert [match["id"] for match in by_id] == ["concept.agency"]

    by_category = search_repository.search_cards(ROOT, category="player_experience")
    assert any(match["id"] == "concept.agency" for match in by_category)

    by_tag = search_repository.search_cards(ROOT, tag="run_playtest")
    assert by_tag
    assert all("run_playtest" in match["godot_sight_checks"] for match in by_tag)
