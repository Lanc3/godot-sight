from __future__ import annotations

import json
from pathlib import Path
from typing import Any


CARD_TYPES = ("pattern", "failure_mode", "evidence_hook", "creative_operator", "concept")


def repository_root(project: str | Path | None = None) -> Path:
    candidates: list[Path] = []
    if project is not None:
        candidates.append(Path(project).expanduser().resolve())
    here = Path(__file__).resolve()
    candidates.extend(here.parents)
    for candidate in candidates:
        repo = candidate / "design-reference" / "concept-repository"
        if (repo / "index.json").exists():
            return repo
    raise FileNotFoundError("Could not find design-reference/concept-repository/index.json.")


def load_cards(project: str | Path | None = None) -> list[dict[str, Any]]:
    root = repository_root(project)
    resolved_root = root.resolve()
    index = json.loads((root / "index.json").read_text(encoding="utf8"))
    cards: list[dict[str, Any]] = []
    for record in index.get("cards", []):
        path = (root / str(record["path"])).resolve()
        if path != resolved_root and resolved_root not in path.parents:
            raise ValueError(f"Concept repository card path escapes repository root: {record['path']}")
        card = json.loads(path.read_text(encoding="utf8"))
        card["_path"] = str(path)
        cards.append(card)
    return cards


def search_knowledge(project: str | Path, query: str, *, limit: int = 16) -> dict[str, Any]:
    tokens = query_tokens(query)
    scored: list[tuple[int, dict[str, Any]]] = []
    for card in load_cards(project):
        score = score_card(card, tokens)
        if score > 0:
            scored.append((score, card))
    scored.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    matches = [summarize_card(card, score) for score, card in scored[:limit]]
    return {
        "query": query,
        "matches": matches,
        "near_matches": [item["id"] for item in matches],
        "overused_patterns": [
            item["id"] for item in matches if item.get("card_type") == "pattern" and "cooldown" in item.get("name", "").lower()
        ],
        "underexplored_axes": sorted({axis for item in matches for axis in item.get("telemetry_signals", [])})[:8],
        "novelty_risks": sorted({risk for item in matches for risk in item.get("failure_modes", [])})[:8],
    }


def score_card(card: dict[str, Any], tokens: set[str]) -> int:
    text = " ".join(
        flatten_text(
            [
                card.get("id"),
                card.get("name"),
                card.get("card_type"),
                card.get("category"),
                card.get("operator_family"),
                card.get("definition"),
                card.get("design_questions"),
                card.get("related_concepts"),
                card.get("common_failure_modes"),
                card.get("godot_sight_checks"),
                card.get("telemetry_signals"),
                card.get("evidence_tags"),
            ]
        )
    ).lower()
    score = 0
    for token in tokens:
        if token in text:
            score += 4 if token in str(card.get("name", "")).lower() else 1
    if card.get("card_type") == "evidence_hook":
        score += 1
    return score


def summarize_card(card: dict[str, Any], score: int = 0) -> dict[str, Any]:
    return {
        "id": card.get("id", ""),
        "name": card.get("name", ""),
        "card_type": card.get("card_type", ""),
        "category": card.get("category") or card.get("operator_family") or "",
        "definition": card.get("definition", ""),
        "path": card.get("_path", ""),
        "score": score,
        "godot_sight_checks": card.get("godot_sight_checks", []),
        "telemetry_signals": card.get("telemetry_signals", []),
        "evidence_tags": card.get("evidence_tags", []),
        "failure_modes": card.get("common_failure_modes") or card.get("false_positive_risks") or [],
        "evidence_requirements": card.get("evidence_requirements", {}),
        "design_questions": card.get("design_questions", []),
        "creative_operators": card.get("creative_operators", {}),
        "related_concepts": card.get("related_concepts", []),
    }


def query_tokens(query: str) -> set[str]:
    aliases = {
        "wasd": ["movement", "input", "player", "position"],
        "twin": ["movement", "aim", "projectile", "combat"],
        "stick": ["movement", "aim", "input"],
        "shooter": ["combat", "projectile", "feedback"],
        "mouse": ["input", "aim", "pointer"],
        "right": ["input", "fire"],
        "click": ["input", "fire"],
        "enemy": ["enemy", "combat", "target", "damage", "encounter"],
        "enemies": ["enemy", "combat", "target", "damage", "encounter"],
        "health": ["health", "resource", "feedback", "legibility", "ui"],
        "hp": ["health", "resource", "feedback", "legibility", "ui"],
        "bar": ["ui", "feedback", "legibility"],
        "bars": ["ui", "feedback", "legibility"],
        "xp": ["experience", "reward", "resource", "progression", "source"],
        "experience": ["reward", "resource", "progression", "source"],
        "drop": ["loot", "reward", "source", "resource", "pickup"],
        "drops": ["loot", "reward", "source", "resource", "pickup"],
        "loot": ["reward", "source", "resource", "pickup"],
        "pickup": ["collect", "reward", "resource", "resource_gained"],
        "pickups": ["collect", "reward", "resource", "resource_gained"],
        "pick": ["collect", "reward", "resource", "resource_gained"],
        "collect": ["pickup", "reward", "resource", "resource_gained"],
        "level": ["progression", "progression_loop", "reward", "state"],
        "levels": ["progression", "progression_loop", "reward", "state"],
        "levelup": ["progression", "progression_loop", "reward", "state"],
        "upgrade": ["progression", "progression_loop", "reward", "state", "choice"],
        "upgrades": ["progression", "progression_loop", "reward", "state", "choice"],
        "weapon": ["combat", "projectile", "upgrade", "damage"],
        "weapons": ["combat", "projectile", "upgrade", "damage"],
        "card": ["choice", "ui", "reward", "upgrade"],
        "cards": ["choice", "ui", "reward", "upgrade"],
        "choose": ["choice", "agency", "meaningful_choice"],
        "chosen": ["choice", "agency", "meaningful_choice"],
        "choice": ["choice", "agency", "meaningful_choice"],
        "wave": ["wave", "wave_defense", "enemy", "encounter", "difficulty_curve"],
        "waves": ["wave", "wave_defense", "enemy", "encounter", "difficulty_curve"],
        "dash": ["dash", "movement", "position"],
        "onboarding": ["tutorialization", "legibility", "ui"],
        "tutorial": ["tutorialization", "onboarding", "legibility"],
        "economy": ["resource", "source", "sink", "reward"],
        "combat": ["combat", "damage", "telegraph", "feedback"],
        "movement": ["movement", "position", "input", "feel"],
        "ui": ["ui", "legibility", "feedback"],
        "ux": ["ui", "legibility", "feedback", "affordance"],
        "visual": ["visual", "feedback", "legibility", "juice"],
        "vfx": ["visual", "feedback", "juice"],
        "effect": ["visual", "feedback", "juice"],
        "effects": ["visual", "feedback", "juice"],
        "polish": ["feedback", "game_feel", "juice", "legibility"],
        "juice": ["feedback", "game_feel", "visual"],
        "feel": ["game_feel", "feedback", "juice"],
        "affordance": ["affordance", "ui", "legibility"],
    }
    tokens: set[str] = set()
    for raw in query.replace("-", " ").replace("_", " ").replace("/", " ").split():
        token = "".join(ch for ch in raw.lower() if ch.isalnum())
        if not token:
            continue
        tokens.add(token)
        tokens.update(aliases.get(token, []))
    return tokens or {"game", "design", "evidence"}


def infer_feature_kind(text: str) -> str:
    tokens = query_tokens(text)
    if {"movement", "position", "input"} & tokens:
        if {"aim", "projectile", "combat", "fire"} & tokens:
            return "twin_stick_or_combat_movement"
        return "movement"
    if {"combat", "projectile", "damage", "telegraph"} & tokens:
        return "combat"
    if {"ui", "onboarding", "tutorialization", "legibility"} & tokens:
        return "ui_onboarding"
    if {"resource", "source", "sink", "economy"} & tokens:
        return "economy"
    return "generic"


def flatten_text(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [item for child in value.values() for item in flatten_text(child)]
    if isinstance(value, list):
        return [item for child in value for item in flatten_text(child)]
    return [str(value)]
