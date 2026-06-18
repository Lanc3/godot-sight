from __future__ import annotations

from typing import Any

from .feature_spec import (
    atom_summary,
    feature_spec_card_ids,
    feature_spec_evidence_hooks,
    feature_spec_failure_modes,
)
from .knowledge import infer_feature_kind

SCORE_KEYS = [
    "novelty",
    "player_value",
    "coherence",
    "surprise",
    "feasibility",
    "generativity",
    "learnability",
    "production_cost",
    "project_fit",
    "risk",
    "evidence_strength",
    "confidence",
    "atom_coverage",
    "card_grounding_quality",
]

FRONTIER_SLOTS = [
    "safe/high-value",
    "high-novelty",
    "transformational",
    "low-cost prototype",
    "high-legibility",
    "high-generativity",
]


def generate_concepts(
    session_id: str,
    brief: str,
    assumptions: list[str],
    constraints: list[str],
    precedents: dict[str, Any] | None = None,
    feature_spec: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    precedents = precedents or {}
    feature_spec = feature_spec or {}
    if feature_spec.get("atoms"):
        return generate_feature_spec_concepts(session_id, brief, assumptions, constraints, precedents, feature_spec)

    feature_kind = infer_feature_kind(brief)
    knowledge_ids = precedents.get("near_matches", [])[:10]
    evidence_hooks = [
        match["id"]
        for match in precedents.get("matches", [])
        if match.get("card_type") == "evidence_hook"
    ][:6]
    pattern_ids = [
        match["id"]
        for match in precedents.get("matches", [])
        if match.get("card_type") == "pattern"
    ][:6]
    failure_ids = [
        match["id"]
        for match in precedents.get("matches", [])
        if match.get("card_type") == "failure_mode"
    ][:6]
    base = concept_seed(feature_kind, brief)
    return [
        concept(
            session_id,
            f"concept_combine_{feature_kind}_feedback_001",
            f"{base['noun']} Feedback Coupling",
            "combinational",
            f"Combine {base['mechanic']} with persistent feedback so the player can read action, consequence, and recovery in one scene state.",
            [base["verb"], "read", "respond"],
            ["legibility", *base["aesthetics"]],
            ["combine_mechanics"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
        ),
        concept(
            session_id,
            f"concept_explore_{feature_kind}_control_001",
            f"{base['noun']} Control Envelope",
            "exploratory",
            f"Explore input timing, hold duration, feedback persistence, and recovery windows for {base['mechanic']}.",
            ["press", "hold", base["verb"]],
            ["mastery", "clarity", *base["aesthetics"][:1]],
            ["constraint_injection", *constraints[:1]],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
        ),
        concept(
            session_id,
            f"concept_invert_{feature_kind}_cost_001",
            f"{base['noun']} Consequence Inversion",
            "transformational",
            f"Invert one assumption: successful {base['mechanic']} creates a readable future cost or enemy/player state change.",
            [base["verb"], "commit", "recover"],
            ["tension", "mastery", *base["aesthetics"][:1]],
            ["assumption_inversion", *assumptions[:1]],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
        ),
        concept(
            session_id,
            f"concept_transfer_{feature_kind}_timing_001",
            f"{base['noun']} Timing Transfer",
            "combinational",
            f"Transfer timing pressure from another pattern into {base['mechanic']} so the feature creates a deliberate beat, not just a state toggle.",
            [base["verb"], "time", "counter"],
            ["surprise", "mastery", *base["aesthetics"][:1]],
            ["mechanic_transfer"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
        ),
        concept(
            session_id,
            f"concept_repurpose_{feature_kind}_failure_001",
            f"{base['noun']} Failure Repurpose",
            "transformational",
            f"Repurpose the most likely failure mode into a visible rule: if {base['mechanic']} is unclear, make its feedback or recovery state the playable object.",
            [base["verb"], "notice", "adapt"],
            ["tension", "agency", "legibility"],
            ["failure_mode_repurposing"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
        ),
        concept(
            session_id,
            f"concept_low_cost_{feature_kind}_proof_001",
            f"{base['noun']} Runtime Proof Slice",
            "exploratory",
            f"Build the smallest playable slice that proves {base['mechanic']} through one deterministic playtest, screenshot, and evidence bundle.",
            [base["verb"], "observe", "assert"],
            ["learnability", "confidence", *base["aesthetics"][:1]],
            ["exploratory_generation"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
        ),
    ]


def generate_feature_spec_concepts(
    session_id: str,
    brief: str,
    assumptions: list[str],
    constraints: list[str],
    precedents: dict[str, Any],
    feature_spec: dict[str, Any],
) -> list[dict[str, Any]]:
    tags = feature_spec.get("feature_tags", [])
    feature_kind = "_".join(tags[:3]) if tags else infer_feature_kind(brief)
    mechanic = atom_summary(feature_spec)
    knowledge_ids = feature_spec_card_ids(feature_spec)
    evidence_hooks = feature_spec_evidence_hooks(feature_spec)
    pattern_ids = [
        card_id
        for card_id in knowledge_ids
        if card_id.startswith("pattern.")
    ]
    failure_ids = feature_spec_failure_modes(feature_spec)
    required_atoms = [atom.get("id", "") for atom in feature_spec.get("atoms", []) if atom.get("required", True)]
    return [
        concept(
            session_id,
            f"concept_combine_{feature_kind}_atom_loop_001",
            "Card-Grounded Feature Loop",
            "combinational",
            f"Combine {mechanic} into one readable loop where combat consequence, reward, pickup, and progression are visible in the same runtime evidence bundle.",
            feature_verbs(feature_spec, fallback=["attack", "collect", "level"]),
            ["legibility", "reward", "mastery"],
            ["combine_mechanics", "card_grounded_atom_synthesis"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
            feature_spec=feature_spec,
            atom_status="satisfies",
        ),
        concept(
            session_id,
            f"concept_explore_{feature_kind}_pacing_001",
            "Reward Pacing Envelope",
            "exploratory",
            f"Explore timing, visibility, pickup radius, reward amount, and level threshold for {mechanic} while preserving every required atom.",
            feature_verbs(feature_spec, fallback=["test", "collect", "compare"]),
            ["clarity", "pacing", "confidence"],
            ["constraint_injection", *constraints[:1]],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
            feature_spec=feature_spec,
            atom_status="satisfies",
        ),
        concept(
            session_id,
            f"concept_invert_{feature_kind}_reward_risk_001",
            "Reward Risk Inversion",
            "transformational",
            f"Invert the reward assumption for {mechanic}: gaining progression should create a readable future decision or risk, not only a bigger number.",
            feature_verbs(feature_spec, fallback=["earn", "risk", "adapt"]),
            ["tension", "agency", "mastery"],
            ["assumption_inversion", *assumptions[:1]],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
            feature_spec=feature_spec,
            atom_status="transforms",
        ),
        concept(
            session_id,
            f"concept_transfer_{feature_kind}_feedback_001",
            "Feedback Transfer",
            "combinational",
            f"Transfer feedback emphasis from the card repository into {mechanic}: every state change must be readable through HUD, scene state, telemetry, and screenshot evidence.",
            feature_verbs(feature_spec, fallback=["read", "respond", "confirm"]),
            ["legibility", "control", "reward"],
            ["mechanic_transfer"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
            feature_spec=feature_spec,
            atom_status="satisfies",
        ),
        concept(
            session_id,
            f"concept_repurpose_{feature_kind}_failure_001",
            "Failure-Proof Progression Slice",
            "transformational",
            f"Repurpose likely failures in {mechanic} into explicit rules: weak reward, unclear feedback, or hidden state must become visible test failures.",
            feature_verbs(feature_spec, fallback=["notice", "recover", "iterate"]),
            ["clarity", "trust", "mastery"],
            ["failure_mode_repurposing"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
            feature_spec=feature_spec,
            atom_status="satisfies",
        ),
        concept(
            session_id,
            f"concept_low_cost_{feature_kind}_proof_001",
            "Atom Coverage Runtime Proof",
            "exploratory",
            f"Build the smallest playable slice that proves {mechanic} with one deterministic playtest, telemetry trace, screenshot, and coverage report.",
            feature_verbs(feature_spec, fallback=["assert", "observe", "decide"]),
            ["confidence", "learnability", "legibility"],
            ["exploratory_generation"],
            brief,
            knowledge_ids,
            evidence_hooks,
            pattern_ids,
            failure_ids,
            feature_spec=feature_spec,
            atom_status="satisfies",
        ),
    ]


def concept(
    session_id: str,
    concept_id: str,
    title: str,
    mode: str,
    core_change: str,
    verbs: list[str],
    aesthetics: list[str],
    operators: list[str],
    brief: str,
    knowledge_ids: list[str] | None = None,
    evidence_hooks: list[str] | None = None,
    pattern_ids: list[str] | None = None,
    failure_ids: list[str] | None = None,
    feature_spec: dict[str, Any] | None = None,
    atom_status: str = "satisfies",
) -> dict[str, Any]:
    knowledge_ids = knowledge_ids or []
    evidence_hooks = evidence_hooks or []
    pattern_ids = pattern_ids or []
    failure_ids = failure_ids or []
    atom_coverage = feature_atom_coverage(feature_spec or {}, atom_status)
    return {
        "schema_version": "sight.concept_card.v1",
        "id": concept_id,
        "session_id": session_id,
        "title": title,
        "creativity_mode": mode,
        "target_aesthetics": aesthetics,
        "broken_assumptions": [operator for operator in operators if operator.startswith("assumption")],
        "core_change": core_change,
        "player_verbs": verbs,
        "mda_prediction": {
            "mechanics": [core_change],
            "dynamics": ["players must read consequence timing"],
            "aesthetics": aesthetics,
        },
        "minimum_playable_slice": {
            "brief": brief,
            "scene": "res://main.tscn",
            "evidence": ["verify_project", "run_scene", "scene_tree", "screenshot", "run_playtest", "get_logs"],
        },
        "knowledge_refs": knowledge_ids,
        "pattern_refs": pattern_ids,
        "evidence_hooks": evidence_hooks,
        "failure_modes": failure_ids or ["failure.test_fragility", "failure.mechanic_unclear"],
        "risks": ["legibility risk", "needs runtime evidence", *failure_ids[:2]],
        "creative_operators": operators,
        "feature_tags": (feature_spec or {}).get("feature_tags", []),
        "feature_atom_coverage": atom_coverage,
        "covered_feature_atoms": [item["atom_id"] for item in atom_coverage if item["status"] in {"satisfies", "transforms"}],
        "provenance": {
            "created_by": {
                "tool": "sight-creative",
                "operation": "creative_concept_generate",
            },
            "source_artifacts": ["brief.json", "precedents.json", "feature-spec.json"],
            "generated_from_feature_spec": bool((feature_spec or {}).get("atoms")),
        },
    }


def concept_seed(feature_kind: str, brief: str) -> dict[str, Any]:
    if feature_kind == "twin_stick_or_combat_movement":
        return {
            "noun": "Twin-Stick Control",
            "mechanic": "independent movement, aim, and fire",
            "verb": "move",
            "aesthetics": ["control", "responsiveness"],
        }
    if feature_kind == "movement":
        return {
            "noun": "Movement",
            "mechanic": "player movement",
            "verb": "move",
            "aesthetics": ["speed", "flow"],
        }
    if feature_kind == "combat":
        return {
            "noun": "Combat",
            "mechanic": "combat interaction",
            "verb": "attack",
            "aesthetics": ["impact", "tension"],
        }
    if feature_kind == "ui_onboarding":
        return {
            "noun": "Onboarding",
            "mechanic": "player instruction and feedback",
            "verb": "learn",
            "aesthetics": ["clarity", "confidence"],
        }
    if feature_kind == "economy":
        return {
            "noun": "Economy",
            "mechanic": "resource source, sink, and consequence",
            "verb": "spend",
            "aesthetics": ["choice", "tension"],
        }
    return {
        "noun": "Feature",
        "mechanic": brief,
        "verb": "try",
        "aesthetics": ["clarity"],
    }


def evaluate_concepts(concepts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    evaluations = []
    for index, card in enumerate(concepts):
        mode = card["creativity_mode"]
        is_transformational = mode == "transformational"
        is_exploratory = mode == "exploratory"
        atom_coverage = coverage_score(card)
        card_grounding_quality = min(1.0, len(card.get("knowledge_refs", [])) / 8)
        scores = {
            "novelty": 0.86 if is_transformational else 0.62 + index * 0.02,
            "player_value": 0.72 if not is_exploratory else 0.66,
            "coherence": 0.72 if atom_coverage < 1 else 0.82,
            "surprise": 0.82 if is_transformational else 0.58,
            "feasibility": 0.76 if not is_transformational else 0.58,
            "generativity": 0.84 if "failure_mode_repurposing" in card.get("creative_operators", []) else 0.68,
            "learnability": 0.8 if "legibility" in card.get("target_aesthetics", []) else 0.64,
            "production_cost": 0.28 if is_exploratory else 0.46,
            "project_fit": 0.7,
            "risk": 0.62 if is_transformational else 0.36,
            "evidence_strength": 0.82 if card.get("evidence_hooks") else 0.58,
            "confidence": 0.68 if card.get("knowledge_refs") else 0.5,
            "atom_coverage": atom_coverage,
            "card_grounding_quality": card_grounding_quality,
        }
        evaluations.append({"concept_id": card["id"], "creativity_mode": mode, **scores})
    return evaluations


def select_frontier(evaluations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    used: set[str] = set()

    def pick(slot: str, key_fn) -> None:
        available = [item for item in evaluations if item["concept_id"] not in used]
        if not available:
            return
        chosen = max(available, key=key_fn)
        used.add(chosen["concept_id"])
        selected.append({"slot": slot, "concept_id": chosen["concept_id"], "scores": {key: chosen[key] for key in SCORE_KEYS}})

    pick("safe/high-value", lambda item: item["player_value"] + item["feasibility"] - item["risk"])
    pick("high-novelty", lambda item: item["novelty"])
    pick("transformational", lambda item: 1 if item["creativity_mode"] == "transformational" else 0)
    pick("low-cost prototype", lambda item: -item["production_cost"])
    pick("high-legibility", lambda item: item["learnability"] + item["coherence"])
    pick("high-generativity", lambda item: item["generativity"])
    return selected


def feature_verbs(feature_spec: dict[str, Any], fallback: list[str]) -> list[str]:
    verbs: list[str] = []
    for atom in feature_spec.get("atoms", []):
        for verb in atom.get("player_verbs", []):
            if verb not in verbs:
                verbs.append(verb)
    return verbs[:4] or fallback


def feature_atom_coverage(feature_spec: dict[str, Any], status: str) -> list[dict[str, str]]:
    return [
        {
            "atom_id": atom.get("id", ""),
            "label": atom.get("label", ""),
            "status": status,
        }
        for atom in feature_spec.get("atoms", [])
    ]


def coverage_score(card: dict[str, Any]) -> float:
    coverage = card.get("feature_atom_coverage") or []
    if not coverage:
        return 0.0
    covered = [
        item
        for item in coverage
        if item.get("status") in {"satisfies", "transforms"}
    ]
    return round(len(covered) / len(coverage), 3)
