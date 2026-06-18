#!/usr/bin/env python3
"""Validate the Sight Design Knowledge seed repository.

This validator intentionally uses only the Python standard library so Codex,
CI, and contributors can run it without installing jsonschema.
It performs structural validation, count checks, ID uniqueness, source-ref checks,
and required-field checks for each card family.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REQUIRED_BY_TYPE = {
    "concept": [
        "schema_version","card_type","id","name","category","status","definition",
        "why_it_matters","related_concepts","design_questions","common_failure_modes",
        "creative_operators","evidence_requirements","godot_sight_checks","telemetry_signals",
        "agent_usage","source_refs","review"
    ],
    "pattern": [
        "schema_version","card_type","id","name","category","status","definition",
        "design_intent","common_variants","related_concepts","design_questions",
        "common_failure_modes","creative_operators","evidence_requirements",
        "godot_sight_checks","telemetry_signals","evidence_tags","agent_usage","source_refs","review"
    ],
    "failure_mode": [
        "schema_version","card_type","id","name","category","status","definition",
        "symptoms","likely_root_causes","detection_questions","repair_strategies",
        "evidence_requirements","godot_sight_checks","telemetry_signals",
        "creative_repairs","agent_usage","source_refs","review"
    ],
    "creative_operator": [
        "schema_version","card_type","id","name","operator_family","status","definition",
        "use_when","do_not_use_when","transformation_rule","steps","before_after_example",
        "risks","evidence_requirements","likely_tools","telemetry_signals","source_refs","review"
    ],
    "evidence_hook": [
        "schema_version","card_type","id","name","category","status","definition",
        "observes","why_it_matters","instrumentation_guidance","godot_sight_checks",
        "playtest_steps","telemetry_signals","interpretation_rules","false_positive_risks",
        "agent_usage","source_refs","review"
    ],
}

EXPECTED_COUNTS = {
    "concept": 40,
    "pattern": 50,
    "failure_mode": 50,
    "creative_operator": 30,
    "evidence_hook": 30,
}

def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"{path}: invalid JSON: {exc}") from exc

def main(repo: str = ".") -> int:
    root = Path(repo)
    source_registry = load_json(root / "sources" / "source-registry.json")
    source_ids = {s["id"] for s in source_registry.get("sources", [])}

    card_files = sorted((root / "cards").rglob("*.json"))
    ids = set()
    counts = {key: 0 for key in EXPECTED_COUNTS}
    errors = []

    for path in card_files:
        try:
            card = load_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue

        ctype = card.get("card_type")
        cid = card.get("id")
        if ctype not in REQUIRED_BY_TYPE:
            errors.append(f"{path}: unknown card_type {ctype!r}")
            continue

        counts[ctype] += 1

        if not cid:
            errors.append(f"{path}: missing id")
        elif cid in ids:
            errors.append(f"{path}: duplicate id {cid}")
        else:
            ids.add(cid)

        for field in REQUIRED_BY_TYPE[ctype]:
            if field not in card:
                errors.append(f"{path}: missing required field {field}")
            elif isinstance(card[field], (list, dict)) and not card[field]:
                errors.append(f"{path}: required field {field} is empty")

        for ref in card.get("source_refs", []):
            sid = ref.get("source_id")
            if sid not in source_ids:
                errors.append(f"{path}: unknown source_id {sid!r}")

        if "evidence_requirements" in card:
            er = card["evidence_requirements"]
            if not isinstance(er, dict) or not any(k in er for k in ("functional","experiential_proxy","negative_checks")):
                errors.append(f"{path}: evidence_requirements must include functional/experiential_proxy/negative_checks sections")

        if "telemetry_signals" in card:
            for sig in card["telemetry_signals"]:
                if not isinstance(sig, str) or not sig:
                    errors.append(f"{path}: invalid telemetry signal {sig!r}")

    for ctype, expected in EXPECTED_COUNTS.items():
        if counts[ctype] != expected:
            errors.append(f"expected {expected} {ctype} cards, found {counts[ctype]}")

    if len(ids) != sum(EXPECTED_COUNTS.values()):
        errors.append(f"expected {sum(EXPECTED_COUNTS.values())} unique ids, found {len(ids)}")

    if errors:
        print("FAILED")
        for err in errors:
            print(f"- {err}")
        return 1

    print("OK")
    print(json.dumps({"counts": counts, "total_cards": len(ids)}, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
