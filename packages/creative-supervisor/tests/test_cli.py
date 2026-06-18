from __future__ import annotations

import json
from pathlib import Path

import pytest

from sight_creative_supervisor.cli import main
from sight_creative_supervisor.knowledge import load_cards
from sight_creative_supervisor.operations import analyze_evidence_bundle, functional_findings


def make_project(tmp_path: Path) -> Path:
    project = tmp_path / "game"
    project.mkdir()
    (project / "project.godot").write_text(
        "\n".join(
            [
                "config_version=5",
                "",
                "[application]",
                'config/name="Creative Test Project"',
                'run/main_scene="res://main.tscn"',
                "",
                "[autoload]",
                'GodotSightBridge="*res://addons/godot_sight_bridge/godot_sight_bridge.gd"',
            ]
        ),
        encoding="utf8",
    )
    return project


def run_cli(capsys, args: list[str], expected_code: int = 0) -> dict:
    code = main(args)
    captured = capsys.readouterr()
    assert code == expected_code, captured.out
    return json.loads(captured.out)


def test_full_phase_four_session_flow(capsys, tmp_path: Path) -> None:
    project = make_project(tmp_path)
    session_id = "session_test_001"

    commands = [
        ["session", "start", "--project", str(project), "--session-id", session_id],
        ["brief", "create", "--project", str(project), "--session-id", session_id, "--brief", "Make dash more interesting.", "--target-aesthetic", "tension"],
        ["project-dna", "--project", str(project), "--session-id", session_id],
        ["design-space", "map", "--project", str(project), "--session-id", session_id],
        ["assumption", "mine", "--project", str(project), "--session-id", session_id],
        ["precedent", "search", "--project", str(project), "--session-id", session_id, "--query", "dash"],
        ["feature-spec", "create", "--project", str(project), "--session-id", session_id],
        ["concept", "generate", "--project", str(project), "--session-id", session_id],
        ["concept", "evaluate", "--project", str(project), "--session-id", session_id],
        ["frontier", "select", "--project", str(project), "--session-id", session_id],
        ["experiment", "compile", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_test_001"],
        ["experiment", "validate", "--project", str(project), "--session-id", session_id],
    ]

    response = {}
    for command in commands:
        response = run_cli(capsys, command)
        assert response["ok"] is True

    assert response["state"] == "implementation_ready"
    session_dir = project / "design" / "creative_sessions" / session_id
    assert (session_dir / "session.json").exists()
    assert (session_dir / "brief.json").exists()
    assert (session_dir / "project-dna.json").exists()
    assert (session_dir / "design-space.json").exists()
    assert (session_dir / "assumptions.json").exists()
    assert (session_dir / "precedents.json").exists()
    assert (session_dir / "feature-spec.json").exists()
    assert (session_dir / "candidates.json").exists()
    assert (session_dir / "evaluation-matrix.json").exists()
    assert (session_dir / "selected-frontier.json").exists()
    assert (session_dir / "experiments" / "exp_test_001.yaml").exists()
    assert (session_dir / "handoffs" / "exp_test_001.codex.md").exists()
    assert (session_dir / "experiments" / "exp_test_001.scene-test-plan.md").exists()
    assert (session_dir / "experiments" / "exp_test_001.telemetry.md").exists()
    assert (session_dir / "experiments" / "exp_test_001.evidence.md").exists()
    assert (project / "playtests" / "creative" / "exp_test_001.yml").exists()
    assert (session_dir / "implementation-ready.json").exists()
    assert not (session_dir / "decision.json").exists()

    candidates = json.loads((session_dir / "candidates.json").read_text(encoding="utf8"))
    modes = {concept["creativity_mode"] for concept in candidates["concepts"]}
    assert modes == {"combinational", "exploratory", "transformational"}
    assert any("assumption_inversion" in concept["creative_operators"] for concept in candidates["concepts"])
    assert any("constraint_injection" in concept["creative_operators"] for concept in candidates["concepts"])
    assert any("mechanic_transfer" in concept["creative_operators"] for concept in candidates["concepts"])
    assert any("failure_mode_repurposing" in concept["creative_operators"] for concept in candidates["concepts"])
    assert all("feature_atom_coverage" in concept for concept in candidates["concepts"])

    matrix = json.loads((session_dir / "evaluation-matrix.json").read_text(encoding="utf8"))
    required_scores = {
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
    }
    assert matrix["evaluations"]
    assert required_scores.issubset(matrix["evaluations"][0])

    frontier = json.loads((session_dir / "selected-frontier.json").read_text(encoding="utf8"))
    slots = {entry["slot"] for entry in frontier["frontier"]}
    assert slots == {
        "safe/high-value",
        "high-novelty",
        "transformational",
        "low-cost prototype",
        "high-legibility",
        "high-generativity",
    }

    handoff = (session_dir / "handoffs" / "exp_test_001.codex.md").read_text(encoding="utf8")
    assert "playtests/creative/exp_test_001.yml" in handoff
    assert "Iterate if" in handoff
    assert "Reject if" in handoff
    assert "Reframe if" in handoff

    playtest = (project / "playtests" / "creative" / "exp_test_001.yml").read_text(encoding="utf8")
    assert "assert_node_exists" in playtest
    assert "screenshot" in playtest

    evidence_checklist = (session_dir / "experiments" / "exp_test_001.evidence.md").read_text(encoding="utf8")
    assert "Project verifies" in evidence_checklist
    assert "Feature playtest runs behavior assertions" in evidence_checklist

    blocked_decision = run_cli(
        capsys,
        ["decision", "record", "--project", str(project), "--session-id", session_id, "--status", "iterate"],
        expected_code=1,
    )
    assert blocked_decision["status"] == "blocked"
    assert blocked_decision["suggested_next_tools"] == ["creative_experiment_run"]


def test_creative_runtime_evidence_lifecycle_is_required(capsys, tmp_path: Path, monkeypatch) -> None:
    import sight_creative_supervisor.operations as operations

    project = make_project(tmp_path)
    session_id = "session_runtime_001"

    for command in [
        ["session", "start", "--project", str(project), "--session-id", session_id],
        ["brief", "create", "--project", str(project), "--session-id", session_id, "--brief", "Add smooth twin-stick shooter controls with WASD, mouse aim, and right click.", "--target-aesthetic", "control"],
        ["project-dna", "--project", str(project), "--session-id", session_id],
        ["design-space", "map", "--project", str(project), "--session-id", session_id],
        ["assumption", "mine", "--project", str(project), "--session-id", session_id],
        ["precedent", "search", "--project", str(project), "--session-id", session_id, "--query", "twin stick movement aim fire"],
        ["feature-spec", "create", "--project", str(project), "--session-id", session_id],
        ["concept", "generate", "--project", str(project), "--session-id", session_id],
        ["concept", "evaluate", "--project", str(project), "--session-id", session_id],
        ["frontier", "select", "--project", str(project), "--session-id", session_id],
        ["experiment", "compile", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_twin_test"],
        ["experiment", "validate", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_twin_test"],
    ]:
        response = run_cli(capsys, command)
        assert response["ok"] is True

    session_dir = project / "design" / "creative_sessions" / session_id
    playtest = (project / "playtests" / "creative" / "exp_twin_test.yml").read_text(encoding="utf8")
    assert "playwrite_replay" in playtest
    assert "assert_position_changed" in playtest
    assert "assert_event_count" in playtest
    assert "assert_metric_range" in playtest
    assert "assert_state_entered" in playtest
    assert "Moved: yes" in playtest
    assert (project / "playtests" / "creative" / "exp_twin_test.playwrite.yml").exists()

    def fake_run(project_path: str, experiment: dict) -> dict:
        return {
            "schema_version": "sight.evidence_bundle.v1",
            "session_id": session_id,
            "experiment_id": experiment["experiment_id"],
            "created_at": "2026-06-17T00:00:00Z",
            "godot_sight": {
                "verify_project": {"status": "success"},
                "run_scene": {"status": "success"},
                "screenshot": {"status": "success"},
                "playtest": {
                    "status": "success",
                    "playtest_status": "success",
                    "assertions": [
                        {"kind": "assert_position_changed"},
                        {"kind": "assert_text_contains", "expected_substring": "Moved: yes"},
                        {"kind": "assert_text_contains", "expected_substring": "Shots: 1"},
                        {"kind": "assert_event_count", "event": "right_click_fired", "count": 1},
                        {"kind": "assert_metric_range", "metric": "player_speed", "values": [150]},
                    ],
                    "screenshots": ["shot.png"],
                },
                "telemetry": {
                    "status": "success",
                    "event_count": 8,
                    "event_names": [
                        "aim_updated",
                        "experiment_started",
                        "feedback_shown",
                        "mechanic_triggered",
                        "movement_feedback_shown",
                        "player_position_changed",
                        "right_click_fired",
                        "shot_feedback_visible",
                    ],
                    "metric_names": ["player_speed"],
                    "state_names": ["combat_phase"],
                    "trace_file": "trace.json",
                },
            },
            "functional_findings": {
                "status": "success",
                "proven": ["movement, aim, and fire are proven in one runtime evidence bundle"],
                "missing_or_unproven": [],
                "assertion_kinds": ["assert_event_count", "assert_metric_range", "assert_position_changed", "assert_text_contains"],
                "telemetry": {
                    "status": "success",
                    "event_count": 8,
                    "event_names": [
                        "aim_updated",
                        "experiment_started",
                        "feedback_shown",
                        "mechanic_triggered",
                        "movement_feedback_shown",
                        "player_position_changed",
                        "right_click_fired",
                        "shot_feedback_visible",
                    ],
                    "missing_events": [],
                    "trace_file": "trace.json",
                },
            },
            "artifacts": {},
            "errors": [],
        }

    monkeypatch.setattr(operations, "run_godot_sight_evidence", fake_run)

    for command in [
        ["experiment", "run", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_twin_test"],
        ["evidence", "analyze", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_twin_test"],
        ["mda", "analyze", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_twin_test"],
    ]:
        response = run_cli(capsys, command)
        assert response["ok"] is True

    blocked_accept = run_cli(
        capsys,
        ["decision", "record", "--project", str(project), "--session-id", session_id, "--status", "accepted"],
        expected_code=1,
    )
    assert blocked_accept["status"] == "failed"
    assert blocked_accept["error"]["category"] == "policy_violation"

    decision = run_cli(
        capsys,
        ["decision", "record", "--project", str(project), "--session-id", session_id, "--status", "iterate"],
    )
    assert decision["state"] == "decision_recorded"
    saved = json.loads((session_dir / "decision.json").read_text(encoding="utf8"))
    assert saved["experiment_id"] == "exp_twin_test"
    assert saved["evidence_summary"]["functional_status"] == "success"
    assert saved["evidence_summary"]["telemetry"]["event_count"] == 8
    assert saved["accepted_by"] == "agent_with_policy"


def test_enemy_xp_request_produces_card_grounded_feature_spec_and_playtest(capsys, tmp_path: Path) -> None:
    project = make_project(tmp_path)
    session_id = "session_enemy_xp_001"
    brief = "Update the shooter with enemies with health bars that drop XP for the player to pick up where the player can level up."

    for command in [
        ["session", "start", "--project", str(project), "--session-id", session_id],
        ["brief", "create", "--project", str(project), "--session-id", session_id, "--brief", brief, "--target-aesthetic", "mastery"],
        ["project-dna", "--project", str(project), "--session-id", session_id],
        ["design-space", "map", "--project", str(project), "--session-id", session_id],
        ["assumption", "mine", "--project", str(project), "--session-id", session_id],
        ["precedent", "search", "--project", str(project), "--session-id", session_id, "--query", "shooter enemies health bars xp drops pickup level up"],
        ["feature-spec", "create", "--project", str(project), "--session-id", session_id],
        ["concept", "generate", "--project", str(project), "--session-id", session_id],
        ["concept", "evaluate", "--project", str(project), "--session-id", session_id],
        ["frontier", "select", "--project", str(project), "--session-id", session_id],
        ["experiment", "compile", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_enemy_xp"],
        ["experiment", "validate", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_enemy_xp"],
    ]:
        response = run_cli(capsys, command)
        assert response["ok"] is True

    session_dir = project / "design" / "creative_sessions" / session_id
    feature_spec = json.loads((session_dir / "feature-spec.json").read_text(encoding="utf8"))
    atom_ids = {atom["id"] for atom in feature_spec["atoms"]}
    assert {
        "actor.enemy",
        "ui.enemy_health_bar",
        "mechanic.enemy_damage_defeat",
        "mechanic.xp_drop",
        "mechanic.xp_pickup",
        "resource.xp",
        "progression.level_threshold",
        "progression.player_level_up",
        "ui.xp_level_hud",
    }.issubset(atom_ids)

    grounded_card_ids = {
        card["id"]
        for atom in feature_spec["atoms"]
        for card in atom["cards"]
    }
    assert {
        "pattern.health",
        "pattern.loot_drop",
        "concept.reward",
        "concept.resource",
        "concept.source",
        "concept.sink",
        "concept.progression_loop",
        "failure.weak_reward",
        "failure.unclear_feedback",
        "failure.resource_starvation",
        "failure.unintended_exploit",
    }.issubset(grounded_card_ids)

    candidates = json.loads((session_dir / "candidates.json").read_text(encoding="utf8"))
    candidate_text = "\n".join(
        concept["title"] + "\n" + concept["core_change"]
        for concept in candidates["concepts"]
    )
    assert "enemy" in candidate_text.lower()
    assert "xp" in candidate_text.lower()
    assert "pickup" in candidate_text.lower()
    assert "level" in candidate_text.lower()
    assert all("feature_atom_coverage" in concept for concept in candidates["concepts"])
    assert all(grounded_card_ids.issubset(set(concept["knowledge_refs"])) for concept in candidates["concepts"])

    experiment = (session_dir / "experiments" / "exp_enemy_xp.yaml").read_text(encoding="utf8")
    assert "feature_spec" in experiment
    assert "spec_coverage" in experiment
    assert "enemy_hit" in experiment
    assert "xp_drop_spawned" in experiment
    assert "xp_picked_up" in experiment
    assert "player_leveled_up" in experiment
    assert "xp_total" in experiment
    assert "player_level" in experiment

    playtest = (project / "playtests" / "creative" / "exp_enemy_xp.yml").read_text(encoding="utf8")
    assert "/root/Main/Enemies/Enemy01/HealthText" in playtest
    assert "/root/Main/XPDrops/XPDrop01" in playtest
    assert "/root/Main/HUD/XPLabel" in playtest
    assert "/root/Main/HUD/LevelLabel" in playtest
    assert "Defeated" in playtest
    assert "Total: 3" in playtest
    assert "Level: 2" in playtest
    assert "assert_event_count" in playtest
    assert "assert_metric_range" in playtest
    assert "assert_state_entered" in playtest


def test_upgrade_card_wave_request_preserves_choice_pool_and_waves(capsys, tmp_path: Path) -> None:
    project = make_project(tmp_path)
    session_id = "session_upgrade_cards_wave_001"
    brief = (
        "When the player levels up, a new weapon upgrade can be chosen from 1 of 3 cards "
        "each time the player gets a new level. Create 20 cards and a simple enemy wave system."
    )

    for command in [
        ["session", "start", "--project", str(project), "--session-id", session_id],
        ["brief", "create", "--project", str(project), "--session-id", session_id, "--brief", brief, "--target-aesthetic", "strategic mastery"],
        ["project-dna", "--project", str(project), "--session-id", session_id],
        ["design-space", "map", "--project", str(project), "--session-id", session_id],
        ["assumption", "mine", "--project", str(project), "--session-id", session_id],
        ["precedent", "search", "--project", str(project), "--session-id", session_id, "--query", "level up weapon upgrade card choice 1 of 3 upgrade cards enemy wave system"],
        ["feature-spec", "create", "--project", str(project), "--session-id", session_id],
        ["concept", "generate", "--project", str(project), "--session-id", session_id],
        ["concept", "evaluate", "--project", str(project), "--session-id", session_id],
        ["frontier", "select", "--project", str(project), "--session-id", session_id],
        ["experiment", "compile", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_upgrade_cards_wave"],
        ["experiment", "validate", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_upgrade_cards_wave"],
    ]:
        response = run_cli(capsys, command)
        assert response["ok"] is True

    session_dir = project / "design" / "creative_sessions" / session_id
    feature_spec = json.loads((session_dir / "feature-spec.json").read_text(encoding="utf8"))
    atom_ids = {atom["id"] for atom in feature_spec["atoms"]}
    assert {
        "content.weapon_upgrade_pool",
        "progression.weapon_upgrade_choice",
        "mechanic.weapon_upgrade_apply",
        "system.enemy_wave",
        "progression.player_level_up",
        "actor.enemy",
        "mechanic.enemy_damage_defeat",
    }.issubset(atom_ids)

    grounded_card_ids = {
        card["id"]
        for atom in feature_spec["atoms"]
        for card in atom["cards"]
    }
    assert {
        "concept.meaningful_choice",
        "concept.agency",
        "concept.expression",
        "pattern.upgrade",
        "pattern.wave_defense",
        "concept.difficulty_curve",
        "evidence.choice_selected",
        "evidence.branch_diverged",
        "failure.dominant_strategy",
        "failure.power_creep",
    }.issubset(grounded_card_ids)

    candidates = json.loads((session_dir / "candidates.json").read_text(encoding="utf8"))
    candidate_text = "\n".join(
        concept["title"] + "\n" + concept["core_change"]
        for concept in candidates["concepts"]
    ).lower()
    assert "20-card weapon upgrade pool" in candidate_text
    assert "level-up weapon upgrade choice" in candidate_text
    assert "chosen weapon upgrade applied" in candidate_text
    assert "simple enemy wave system" in candidate_text

    experiment = (session_dir / "experiments" / "exp_upgrade_cards_wave.yaml").read_text(encoding="utf8")
    assert "upgrade_pool_created" in experiment
    assert "upgrade_choices_presented" in experiment
    assert "upgrade_card_chosen" in experiment
    assert "weapon_upgraded" in experiment
    assert "enemy_wave_started" in experiment
    assert "enemy_wave_completed" in experiment
    assert "upgrade_pool_size" in experiment
    assert "weapon_damage" in experiment
    assert "current_wave" in experiment
    assert "status: covered" in experiment

    playtest = (project / "playtests" / "creative" / "exp_upgrade_cards_wave.yml").read_text(encoding="utf8")
    assert "/root/Main/HUD/UpgradeDeckLabel" in playtest
    assert "/root/Main/HUD/UpgradePanel/Card1" in playtest
    assert "/root/Main/HUD/UpgradePanel/Card2" in playtest
    assert "/root/Main/HUD/UpgradePanel/Card3" in playtest
    assert "Upgrade pool: 20" in playtest
    assert "Rapid Barrel" in playtest
    assert "Chosen:" in playtest
    assert "Upgrades: 1" in playtest
    assert "Damage: 2" in playtest
    assert "Wave: 2" in playtest
    assert "Enemy04" in playtest


def test_vague_feature_request_gets_production_quality_atoms(capsys, tmp_path: Path) -> None:
    project = make_project(tmp_path)
    session_id = "session_vague_polish_001"
    brief = "Make the dash feel better and more readable."

    for command in [
        ["session", "start", "--project", str(project), "--session-id", session_id],
        ["brief", "create", "--project", str(project), "--session-id", session_id, "--brief", brief, "--target-aesthetic", "game feel"],
        ["project-dna", "--project", str(project), "--session-id", session_id],
        ["design-space", "map", "--project", str(project), "--session-id", session_id],
        ["assumption", "mine", "--project", str(project), "--session-id", session_id],
        ["precedent", "search", "--project", str(project), "--session-id", session_id, "--query", "dash feel readability visual feedback polish ui"],
        ["feature-spec", "create", "--project", str(project), "--session-id", session_id],
        ["concept", "generate", "--project", str(project), "--session-id", session_id],
        ["concept", "evaluate", "--project", str(project), "--session-id", session_id],
        ["frontier", "select", "--project", str(project), "--session-id", session_id],
        ["experiment", "compile", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_vague_polish"],
        ["experiment", "validate", "--project", str(project), "--session-id", session_id, "--experiment-id", "exp_vague_polish"],
    ]:
        response = run_cli(capsys, command)
        assert response["ok"] is True

    session_dir = project / "design" / "creative_sessions" / session_id
    feature_spec = json.loads((session_dir / "feature-spec.json").read_text(encoding="utf8"))
    atom_ids = {atom["id"] for atom in feature_spec["atoms"]}
    assert {
        "experience.cause_effect_readability",
        "feedback.action_confirmation",
        "visual.feedback_effects",
        "ui.visual_hierarchy",
        "ux.interaction_affordance",
        "polish.juice_pass",
        "evidence.visual_composition",
    }.issubset(atom_ids)
    assert feature_spec["quality_profile"]["mode"] == "production"
    assert "production_quality" in feature_spec["feature_tags"]

    quality_atoms = [
        atom
        for atom in feature_spec["atoms"]
        if "production_quality" in atom["feature_tags"]
    ]
    assert quality_atoms
    assert all("screenshot" in atom["evidence_requirements"]["runtime_evidence"] for atom in quality_atoms)
    assert all(atom["evidence_requirements"]["telemetry_events"] for atom in quality_atoms)

    grounded_card_ids = {
        card["id"]
        for atom in quality_atoms
        for card in atom["cards"]
    }
    assert {
        "concept.feedback",
        "concept.legibility",
        "concept.affordance",
        "concept.game_feel",
        "evidence.feedback_shown",
        "evidence.ui_text_visible",
        "failure.unclear_feedback",
        "failure.visual_noise",
        "failure.ui_clutter",
    }.issubset(grounded_card_ids)

    experiment = (session_dir / "experiments" / "exp_vague_polish.yaml").read_text(encoding="utf8")
    assert "visual_evidence_contract" in experiment
    assert "state_change_feedback_shown" in experiment
    assert "visual_feedback_effect_shown" in experiment
    assert "ui_hierarchy_presented" in experiment
    assert "polish_feedback_played" in experiment
    assert "feature_initial" in experiment
    assert "feature_feedback" in experiment
    assert "feature_resolved" in experiment

    handoff = (session_dir / "handoffs" / "exp_vague_polish.codex.md").read_text(encoding="utf8")
    assert "Screenshots prove readability, feedback, visual hierarchy, and polish" in handoff
    assert "production obligations" in handoff

    playtest = (project / "playtests" / "creative" / "exp_vague_polish.yml").read_text(encoding="utf8")
    assert "assert_event_count" in playtest
    assert "state_change_feedback_shown" in playtest
    assert "visual_feedback_effect_shown" in playtest
    assert "polish_feedback_played" in playtest
    assert "screenshot:" in playtest


def test_session_status_resumes_from_manifest(capsys, tmp_path: Path) -> None:
    project = make_project(tmp_path)
    session_id = "session_status_001"

    run_cli(capsys, ["session", "start", "--project", str(project), "--session-id", session_id])
    run_cli(
        capsys,
        [
            "brief",
            "create",
            "--project",
            str(project),
            "--session-id",
            session_id,
            "--brief",
            "Improve onboarding.",
        ],
    )

    response = run_cli(capsys, ["session", "status", "--project", str(project), "--session-id", session_id])
    assert response["state"] == "briefed"
    assert response["suggested_next_tools"] == ["creative_project_dna"]


def test_invalid_workflow_jump_is_blocked(capsys, tmp_path: Path) -> None:
    project = make_project(tmp_path)
    session_id = "session_blocked_001"

    run_cli(capsys, ["session", "start", "--project", str(project), "--session-id", session_id])
    response = run_cli(
        capsys,
        ["concept", "generate", "--project", str(project), "--session-id", session_id],
        expected_code=1,
    )

    assert response["status"] == "blocked"
    assert response["error"]["category"] == "invalid_workflow_state"
    assert response["suggested_next_tools"] == ["creative_brief_create"]


def test_concept_repository_rejects_card_path_traversal(tmp_path: Path) -> None:
    project = tmp_path / "game"
    repo = project / "design-reference" / "concept-repository"
    repo.mkdir(parents=True)
    (project / "outside.json").write_text("{}", encoding="utf8")
    (repo / "index.json").write_text(
        json.dumps(
            {
                "cards": [
                    {
                        "id": "malicious.card",
                        "path": "../outside.json",
                    }
                ]
            }
        ),
        encoding="utf8",
    )

    with pytest.raises(ValueError, match="escapes repository root"):
        load_cards(project)


def test_evidence_analysis_marks_missing_feature_atom_unproven() -> None:
    experiment = {
        "experiment_id": "exp_missing_atom",
        "session_id": "session_missing_atom",
        "runtime_evidence": {"get_telemetry": True},
        "telemetry_requirements": {"required_events": ["player_leveled_up"]},
        "evidence_contract": {
            "required_claims": [
                "feature atom proven: Player level-up",
            ],
        },
        "spec_coverage": {
            "atoms": {
                "progression.player_level_up": {
                    "label": "Player level-up",
                    "playtest_assertions": ["assert_event_count"],
                    "telemetry_events": ["player_leveled_up"],
                }
            }
        },
    }
    responses = {
        "verify_project": {"status": "success"},
        "run_scene": {"status": "success"},
        "screenshot": {"status": "success"},
        "playtest": {
            "data": {
                "playtest_result": {
                    "status": "success",
                    "assertions": [{"kind": "assert_event_count"}],
                }
            }
        },
        "telemetry": {
            "status": "success",
            "data": {
                "telemetry_trace": {
                    "events": [],
                }
            },
        },
    }

    findings = functional_findings(experiment, responses, [])
    evidence = {
        "functional_findings": findings,
        "godot_sight": {},
    }
    analysis = analyze_evidence_bundle("session_missing_atom", experiment, evidence)

    assert "feature atom proven: Player level-up" in findings["missing_or_unproven"]
    assert "feature atom proven: Player level-up" in analysis["unproven_claims"]
