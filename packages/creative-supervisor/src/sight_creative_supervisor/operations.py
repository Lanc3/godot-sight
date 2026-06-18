from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .artifacts import (
    ensure_session_dirs,
    latest_session_id,
    manifest_path,
    read_json,
    session_dir,
    write_json,
    write_yaml,
)
from .creative import evaluate_concepts, generate_concepts, select_frontier
from .feature_spec import (
    build_feature_spec,
    feature_spec_card_ids,
    feature_spec_evidence_hooks,
    feature_spec_failure_modes,
    ordered_unique,
)
from .knowledge import infer_feature_kind, search_knowledge
from .state import is_allowed, next_allowed_tools, transition_for


class CommandError(ValueError):
    def __init__(
        self,
        category: str,
        message: str,
        suggested_next_action: str,
        suggested_next_tools: list[str] | None = None,
    ):
        super().__init__(message)
        self.category = category
        self.suggested_next_action = suggested_next_action
        self.suggested_next_tools = suggested_next_tools or []


def handle_command(command: str, **kwargs: Any) -> dict[str, Any]:
    if command == "creative_session_start":
        return start_session(**kwargs)
    if command == "creative_session_status":
        return session_status(**kwargs)
    return run_transition(command, **kwargs)


def start_session(project: str, session_id: str | None = None) -> dict[str, Any]:
    session_id = session_id or new_session_id()
    root = ensure_session_dirs(project, session_id)
    manifest = {
        "schema_version": "sight.creative_session.v1",
        "session_id": session_id,
        "project": str(Path(project).expanduser().resolve()),
        "state": "created",
        "created_at": now_iso(),
        "artifacts": {},
        "next_allowed_tools": next_allowed_tools("created"),
    }
    write_json(root / "session.json", manifest)
    return success(
        command="creative_session_start",
        session_id=session_id,
        state="created",
        artifacts={"manifest": str(root / "session.json")},
        suggested_next_tools=manifest["next_allowed_tools"],
    )


def session_status(project: str, session_id: str | None = None) -> dict[str, Any]:
    resolved = resolve_session_id(project, session_id)
    if resolved is None:
        return failure(
            command="creative_session_status",
            category="session_not_found",
            message="No creative session exists for this project.",
            suggested_next_action="Run `sight-creative session start`.",
            suggested_next_tools=["creative_session_start"],
        )
    manifest = load_manifest(project, resolved)
    return success(
        command="creative_session_status",
        session_id=resolved,
        state=manifest["state"],
        artifacts=manifest.get("artifacts", {}),
        suggested_next_tools=next_allowed_tools(manifest["state"]),
    )


def run_transition(command: str, project: str, session_id: str, **kwargs: Any) -> dict[str, Any]:
    manifest = load_manifest(project, session_id)
    required_state, next_state = transition_for(command, manifest["state"])
    if not is_allowed(manifest["state"], command):
        return blocked(command, manifest["state"])

    try:
        artifact_updates = write_command_artifact(command, project, session_id, kwargs)
    except CommandError as exc:
        return failure(
            command=command,
            category=exc.category,
            message=str(exc),
            suggested_next_action=exc.suggested_next_action,
            suggested_next_tools=exc.suggested_next_tools or next_allowed_tools(manifest["state"]),
        )
    except ValueError as exc:
        return failure(
            command=command,
            category="policy_violation",
            message=str(exc),
            suggested_next_action="Record an iterate/reframe decision or provide explicit human acceptance.",
            suggested_next_tools=next_allowed_tools(manifest["state"]),
        )
    manifest["state"] = next_state
    manifest.setdefault("artifacts", {}).update(artifact_updates)
    manifest["next_allowed_tools"] = next_allowed_tools(next_state)
    write_json(manifest_path(project, session_id), manifest)

    return success(
        command=command,
        session_id=session_id,
        state=next_state,
        artifacts=artifact_updates,
        suggested_next_tools=manifest["next_allowed_tools"],
    )


def write_command_artifact(command: str, project: str, session_id: str, args: dict[str, Any]) -> dict[str, str]:
    root = session_dir(project, session_id)
    if command == "creative_brief_create":
        artifact = {
            "schema_version": "sight.design_brief.v1",
            "session_id": session_id,
            "brief": args.get("brief") or "Explore a creative game design change.",
            "target_aesthetics": args.get("target_aesthetics") or ["clarity"],
            "constraints": args.get("constraints") or [],
            "non_goals": args.get("non_goals") or [],
        }
        path = root / "brief.json"
        write_json(path, artifact)
        return {"brief": str(path)}

    if command == "creative_project_dna":
        artifact = {
            "schema_version": "sight.project_dna.v1",
            "session_id": session_id,
            "project": str(Path(project).expanduser().resolve()),
            **read_project_godot(project),
            "design_pillars": [],
        }
        path = root / "project-dna.json"
        write_json(path, artifact)
        return {"project_dna": str(path)}

    if command == "creative_design_space_map":
        artifact = {
            "schema_version": "sight.design_space.v1",
            "session_id": session_id,
            "axes": [
                {"name": "cost timing", "values": ["immediate", "delayed", "conditional"]},
                {"name": "feedback channel", "values": ["visual", "audio", "telemetry", "playtest"]},
            ],
            "constraints": ["minimum playable slice", "Godot Sight evidence required"],
            "assumptions": ["first idea is not automatically best"],
            "open_regions": ["delayed consequence", "stronger feedback"],
            "forbidden_regions": ["untestable design claim"],
        }
        path = root / "design-space.json"
        write_json(path, artifact)
        return {"design_space": str(path)}

    if command == "creative_assumption_mine":
        artifact = {
            "schema_version": "sight.assumption_map.v1",
            "session_id": session_id,
            "assumptions": [
                {
                    "id": "asm_primary_loop_known",
                    "claim": "The current project loop is understood enough to mutate safely.",
                    "evidence_hook": "evidence__loop_completed",
                }
            ],
        }
        path = root / "assumptions.json"
        write_json(path, artifact)
        return {"assumptions": str(path)}

    if command == "creative_precedent_search":
        artifact = {
            "schema_version": "sight.precedent_hit.v1",
            "query": args.get("query") or "creative game mechanic",
            **search_knowledge(project, args.get("query") or read_optional_json(root / "brief.json").get("brief", "creative game mechanic")),
        }
        path = root / "precedents.json"
        write_json(path, artifact)
        return {"precedents": str(path)}

    if command == "creative_feature_spec_create":
        brief = read_optional_json(root / "brief.json")
        artifact = build_feature_spec(
            session_id=session_id,
            brief=brief.get("brief", "Explore a creative game design change."),
            project=project,
            precedents=read_optional_json(root / "precedents.json"),
            created_at=now_iso(),
        )
        path = root / "feature-spec.json"
        write_json(path, artifact)
        return {"feature_spec": str(path)}

    if command == "creative_concept_generate":
        brief = read_optional_json(root / "brief.json")
        assumption_map = read_optional_json(root / "assumptions.json")
        feature_spec = read_optional_json(root / "feature-spec.json")
        concepts = generate_concepts(
            session_id,
            brief.get("brief", "Explore a creative game design change."),
            [item.get("claim", "") for item in assumption_map.get("assumptions", [])],
            brief.get("constraints", []),
            read_optional_json(root / "precedents.json"),
            feature_spec,
        )
        path = root / "candidates.json"
        write_json(path, {"schema_version": "sight.concept_candidates.v1", "session_id": session_id, "concepts": concepts})
        return {"candidates": str(path)}

    if command == "creative_concept_evaluate":
        candidates = read_optional_json(root / "candidates.json")
        evaluations = evaluate_concepts(candidates.get("concepts", []))
        artifact = {
            "schema_version": "sight.evaluation_matrix.v1",
            "session_id": session_id,
            "evaluations": evaluations,
        }
        path = root / "evaluation-matrix.json"
        write_json(path, artifact)
        return {"evaluation_matrix": str(path)}

    if command == "creative_frontier_select":
        matrix = read_optional_json(root / "evaluation-matrix.json")
        frontier = select_frontier(matrix.get("evaluations", []))
        artifact = {
            "schema_version": "sight.frontier.v1",
            "session_id": session_id,
            "frontier": frontier,
        }
        path = root / "selected-frontier.json"
        write_json(path, artifact)
        return {"frontier": str(path)}

    if command == "creative_experiment_compile":
        experiment_id = args.get("experiment_id") or "exp_generated_001"
        brief = read_optional_json(root / "brief.json")
        feature_spec = read_optional_json(root / "feature-spec.json")
        if not feature_spec.get("atoms"):
            raise CommandError(
                "missing_feature_spec",
                "Cannot compile experiment because no FeatureSpec artifact exists.",
                "Run creative_feature_spec_create before concept generation and experiment compilation.",
                ["creative_feature_spec_create"],
            )
        candidates = read_optional_json(root / "candidates.json").get("concepts", [])
        frontier = read_optional_json(root / "selected-frontier.json").get("frontier", [])
        concept_id = frontier[0]["concept_id"] if frontier else "concept_generated_001"
        concept_card = find_concept(candidates, concept_id)
        legacy_feature_kind = infer_feature_kind(
            " ".join(
                [
                    brief.get("brief", ""),
                    concept_card.get("title", ""),
                    concept_card.get("core_change", ""),
                ]
            )
        )
        playtest_path = Path(project).expanduser().resolve() / "playtests" / "creative" / f"{experiment_id}.yml"
        playwrite_path = playtest_path.with_suffix(".playwrite.yml")
        scene_path = args.get("scene") or read_optional_json(root / "project-dna.json").get("main_scene") or "res://main.tscn"
        evidence_contract = compile_evidence_contract_from_feature_spec(feature_spec, concept_card)
        visual_evidence_contract = compile_visual_evidence_contract(feature_spec)
        codex_tasks = compile_codex_tasks_from_feature_spec(feature_spec, concept_card)
        spec_coverage = compile_spec_coverage(feature_spec, codex_tasks, evidence_contract)
        artifact = {
            "schema_version": "sight.design_experiment.v1",
            "experiment_id": experiment_id,
            "session_id": session_id,
            "concept_id": concept_id,
            "hypothesis": concept_card.get("core_change")
            or "A small evidence-led experiment can validate the concept before production changes.",
            "feature_kind": legacy_feature_kind,
            "feature_tags": feature_spec.get("feature_tags", []),
            "feature_spec": {
                "path": str(root / "feature-spec.json"),
                "required_atom_ids": feature_spec.get("coverage_requirements", {}).get("required_atom_ids", []),
            },
            "scene": {"path": scene_path},
            "implementation_plan": {
                "codex_tasks": codex_tasks,
                "atom_task_map": compile_atom_task_map(feature_spec),
            },
            "runtime_evidence": {
                "verify_project": True,
                "run_scene": True,
                "scene_tree": True,
                "screenshot": True,
                "run_playtest": True,
                "get_logs": True,
                "get_telemetry": evidence_contract["telemetry_required"],
            },
            "telemetry_requirements": {
                "required_events": evidence_contract["telemetry_events"],
                "deferred_if_unavailable": True,
            },
            "evidence_contract": evidence_contract,
            "visual_evidence_contract": visual_evidence_contract,
            "spec_coverage": spec_coverage,
            "knowledge_refs": ordered_unique([*concept_card.get("knowledge_refs", []), *feature_spec_card_ids(feature_spec)]),
            "evidence_hooks": ordered_unique([*concept_card.get("evidence_hooks", []), *feature_spec_evidence_hooks(feature_spec)]),
            "provenance": {
                "created_by": {
                    "tool": "sight-creative",
                    "operation": "creative_experiment_compile",
                },
                "source_artifacts": [
                    "brief.json",
                    "feature-spec.json",
                    "candidates.json",
                    "selected-frontier.json",
                ],
            },
            "success_criteria": {"functional": evidence_contract["required_claims"]},
            "failure_criteria": evidence_contract["failure_criteria"],
            "reframe_triggers": [
                "runtime evidence contradicts the hypothesis",
                "functional evidence passes but the requested player behavior is only proven by proxy",
                "human play evidence rejects the direction",
            ],
        }
        path = root / "experiments" / f"{experiment_id}.yaml"
        write_yaml(path, artifact)
        handoff = root / "handoffs" / f"{experiment_id}.codex.md"
        handoff.write_text(
            "\n".join(
                [
                    f"# Codex Handoff: {experiment_id}",
                    "",
                    "Implement the minimum playable slice described by the DesignExperiment.",
                    "",
                    "## Required Evidence",
                    "",
                    "- `godot-sight verify --json` succeeds.",
                    f"- `godot-sight run --scene {scene_path} --json` succeeds.",
                    "- Scene tree, screenshot, logs, and latest report are collected.",
                    f"- `godot-sight playtest --file playtests/creative/{experiment_id}.yml --json` succeeds.",
                    "- The playtest asserts the feature behavior, not only scene launch.",
                    "- Telemetry events in the telemetry plan are emitted or explicitly marked unavailable.",
                    "- Screenshots prove readability, feedback, visual hierarchy, and polish, not only node existence.",
                    "- UI and player feedback are implemented as production obligations, not placeholder/debug text.",
                    "",
                    "## Decision Pressure",
                    "",
                    "- Iterate if the mechanic works but feedback is unclear.",
                    "- Reject if the minimum scene cannot prove the hypothesis.",
                    "- Reframe if evidence shows a different player behavior is more interesting.",
                    "",
                ]
            ),
            encoding="utf8",
        )
        scene_plan = root / "experiments" / f"{experiment_id}.scene-test-plan.md"
        scene_plan.write_text(
            "\n".join(
                [
                    f"# Scene/Test Plan: {experiment_id}",
                    "",
                    f"- Target scene: `{scene_path}`.",
                    *[f"- {claim}" for claim in evidence_contract["required_claims"]],
                    "- The test must fail if the requested behavior is only represented by source code or generic HUD text.",
                    "- Capture visual states for before, during, feedback, and resolved moments when the feature has UI, UX, or polish atoms.",
                    "- The test must prove the player can read cause, effect, feedback, and current state from visible runtime output.",
                    "",
                ]
            ),
            encoding="utf8",
        )
        telemetry_plan = root / "experiments" / f"{experiment_id}.telemetry.md"
        telemetry_plan.write_text(
            "\n".join(
                [
                    f"# Telemetry Plan: {experiment_id}",
                    "",
                    *[f"- `{event}`" for event in evidence_contract["telemetry_events"]],
                    "",
                ]
            ),
            encoding="utf8",
        )
        evidence_checklist = root / "experiments" / f"{experiment_id}.evidence.md"
        evidence_checklist.write_text(
            "\n".join(
                [
                    f"# Evidence Checklist: {experiment_id}",
                    "",
                    "- [ ] Project verifies.",
                    "- [ ] Scene launches.",
                    "- [ ] Scene tree contains the feature nodes under `/root/Main`.",
                    "- [ ] Screenshot captures the feature after interaction.",
                    "- [ ] Feature playtest runs behavior assertions.",
                    "- [ ] Screenshot sequence proves visual hierarchy, feedback clarity, and polish.",
                    "- [ ] Player can understand cause, effect, confirmation, and recovery path from runtime evidence.",
                    "- [ ] Logs contain no new runtime errors.",
                    "- [ ] Telemetry plan is implemented or explicitly deferred.",
                    "",
                ]
            ),
            encoding="utf8",
        )
        playtest, playwrite = compile_playtest_and_playwrite_from_feature_spec(experiment_id, scene_path, feature_spec)
        write_yaml(playtest_path, playtest)
        artifact_paths = {
            "experiment": str(path),
            "codex_handoff": str(handoff),
            "scene_test_plan": str(scene_plan),
            "telemetry_plan": str(telemetry_plan),
            "evidence_checklist": str(evidence_checklist),
            "playtest": str(playtest_path),
        }
        if playwrite is not None:
            write_yaml(playwrite_path, playwrite)
            artifact_paths["playwrite"] = str(playwrite_path)
        return {
            **artifact_paths,
        }

    if command == "creative_experiment_validate":
        path = root / "implementation-ready.json"
        experiment = latest_experiment(root, args.get("experiment_id"))
        playtest = Path(project).expanduser().resolve() / "playtests" / "creative" / f"{experiment['experiment_id']}.yml"
        spec_coverage = experiment.get("spec_coverage", {})
        missing_atoms = spec_coverage.get("missing_required_atoms", [])
        if missing_atoms:
            raise CommandError(
                "spec_coverage_error",
                "Cannot validate experiment because required FeatureSpec atoms are missing coverage: "
                + ", ".join(f"{item.get('atom_id')}:{item.get('missing')}" for item in missing_atoms),
                "Regenerate the FeatureSpec or experiment so every required atom maps to tasks, evidence, telemetry, and playtest assertions.",
                ["creative_feature_spec_create", "creative_concept_generate", "creative_experiment_compile"],
            )
        if not playtest.exists():
            raise CommandError(
                "missing_artifact",
                f"Compiled playtest not found: {playtest}",
                "Run creative_experiment_compile again.",
                ["creative_experiment_compile"],
            )
        write_json(
            path,
            {
                "session_id": session_id,
                "experiment_id": experiment["experiment_id"],
                "status": "implementation_ready",
                "validated_at": now_iso(),
                "compiled_playtest_exists": playtest.exists(),
                "spec_coverage_status": spec_coverage.get("status"),
                "next_required_tool": "creative_experiment_run",
            },
        )
        return {"implementation_ready": str(path)}

    if command == "creative_experiment_run":
        experiment = latest_experiment(root, args.get("experiment_id"))
        result = run_godot_sight_evidence(project, experiment)
        evidence_dir = root / "evidence"
        evidence_path = evidence_dir / f"{experiment['experiment_id']}.evidence.json"
        write_json(evidence_path, result)
        return {"evidence_bundle": str(evidence_path)}

    if command == "creative_evidence_analyze":
        experiment = latest_experiment(root, args.get("experiment_id"))
        evidence = read_optional_json(root / "evidence" / f"{experiment['experiment_id']}.evidence.json")
        analysis = analyze_evidence_bundle(session_id, experiment, evidence)
        path = root / "evidence" / f"{experiment['experiment_id']}.analysis.json"
        write_json(path, analysis)
        summary_path = root / "evidence" / f"{experiment['experiment_id']}.summary.md"
        summary_path.write_text(render_evidence_summary(analysis), encoding="utf8")
        return {"evidence_analysis": str(path), "evidence_summary": str(summary_path)}

    if command == "creative_mda_analyze":
        experiment = latest_experiment(root, args.get("experiment_id"))
        evidence = read_optional_json(root / "evidence" / f"{experiment['experiment_id']}.analysis.json")
        mda = build_mda_analysis(session_id, experiment, evidence)
        path = root / "mda-analysis.json"
        markdown_path = root / "mda-analysis.md"
        write_json(path, mda)
        markdown_path.write_text(render_mda_markdown(mda), encoding="utf8")
        return {"mda_analysis": str(path), "mda_markdown": str(markdown_path)}

    if command == "creative_reframe_suggest":
        experiment = latest_experiment(root, args.get("experiment_id"))
        mda = read_optional_json(root / "mda-analysis.json")
        reframe = build_reframe_proposal(session_id, experiment, mda)
        path = root / "reframe-proposal.json"
        markdown_path = root / "reframe-report.md"
        write_json(path, reframe)
        markdown_path.write_text(render_reframe_markdown(reframe), encoding="utf8")
        return {"reframe_proposal": str(path), "reframe_report": str(markdown_path)}

    if command == "creative_decision_record":
        experiment = latest_experiment(root, args.get("experiment_id"))
        mda = read_optional_json(root / "mda-analysis.json")
        status = decision_status_from_recommendation(args.get("status") or mda.get("recommendation") or "iterate")
        raw_accepted_by = args.get("accepted_by")
        accepted_by = raw_accepted_by or "agent_with_policy"
        if status == "accepted" and raw_accepted_by != "human":
            raise ValueError("Accepted creative decisions require an explicit accepted_by=human gate.")
        artifact = {
            "schema_version": "sight.design_decision.v1",
            "decision_id": args.get("decision_id") or "decision_generated_001",
            "session_id": session_id,
            "experiment_id": experiment["experiment_id"],
            "created_at": now_iso(),
            "status": status,
            "accepted_by": accepted_by,
            "evidence_summary": decision_evidence_summary(root, experiment["experiment_id"], mda),
            "reasoning": args.get("reasoning") or mda.get("mismatches") or ["Runtime evidence analyzed before decision."],
            "next_steps": args.get("next_steps") or next_steps_for_status(status, mda),
        }
        path = root / "decision.json"
        write_json(path, artifact)
        final_path = root / "final-decision.md"
        final_path.write_text(render_decision_markdown(artifact), encoding="utf8")
        return {"decision": str(path), "final_decision": str(final_path)}

    raise AssertionError(f"Unhandled command: {command}")


def read_project_godot(project: str) -> dict[str, Any]:
    project_file = Path(project).expanduser().resolve() / "project.godot"
    if not project_file.exists():
        return {"main_scene": "", "input_actions": [], "autoloads": []}
    main_scene = ""
    autoloads: list[str] = []
    for raw_line in project_file.read_text(encoding="utf8").splitlines():
        line = raw_line.strip()
        if line.startswith('run/main_scene='):
            main_scene = line.split("=", 1)[1].strip().strip('"')
        elif "=" in line and line.endswith(".gd\""):
            autoloads.append(line.split("=", 1)[0])
    return {"main_scene": main_scene, "input_actions": [], "autoloads": autoloads}


def find_concept(concepts: list[dict[str, Any]], concept_id: str) -> dict[str, Any]:
    for concept in concepts:
        if concept.get("id") == concept_id:
            return concept
    return concepts[0] if concepts else {"id": concept_id, "title": concept_id, "core_change": ""}


def compile_evidence_contract_from_feature_spec(feature_spec: dict[str, Any], concept: dict[str, Any]) -> dict[str, Any]:
    atoms = feature_spec.get("atoms", [])
    telemetry_events = ordered_unique(
        [
            "experiment_started",
            "mechanic_triggered",
            "feedback_shown",
            *[
                event
                for atom in atoms
                for event in atom.get("evidence_requirements", {}).get("telemetry_events", [])
            ],
        ]
    )
    telemetry_metrics = ordered_unique(
        [
            metric
            for atom in atoms
            for metric in atom.get("evidence_requirements", {}).get("telemetry_metrics", [])
        ]
    )
    telemetry_states = [
        state
        for atom in atoms
        for state in atom.get("evidence_requirements", {}).get("telemetry_states", [])
    ]
    required_nodes = ordered_unique(
        [
            "/root/Main",
            *[
                node
                for atom in atoms
                for node in atom.get("evidence_requirements", {}).get("visible_nodes", [])
            ],
        ]
    )
    required_claims = [
        "project verifies",
        "target scene launches",
        "scene tree and screenshot evidence are captured",
        "deterministic feature playtest passes",
        *[f"feature atom proven: {atom.get('label', atom.get('id'))}" for atom in atoms if atom.get("required", True)],
    ]
    return {
        "telemetry_required": True,
        "telemetry_events": telemetry_events,
        "telemetry_metrics": telemetry_metrics,
        "telemetry_states": telemetry_states,
        "required_nodes": required_nodes,
        "required_claims": required_claims,
        "failure_criteria": [
            "project fails to verify",
            "target scene fails to launch",
            "playtest does not assert every required FeatureSpec atom",
            "telemetry is missing for a dynamic FeatureSpec atom",
            "screenshot evidence does not prove readability, feedback, UI hierarchy, or polish atoms",
            "runtime evidence contradicts the requested feature behavior",
        ],
        "knowledge_refs": ordered_unique([*concept.get("knowledge_refs", []), *feature_spec_card_ids(feature_spec)]),
        "evidence_hooks": ordered_unique([*concept.get("evidence_hooks", []), *feature_spec_evidence_hooks(feature_spec)]),
        "failure_modes": ordered_unique([*concept.get("failure_modes", []), *feature_spec_failure_modes(feature_spec)]),
    }


def compile_visual_evidence_contract(feature_spec: dict[str, Any]) -> dict[str, Any]:
    quality_atoms = [
        atom
        for atom in feature_spec.get("atoms", [])
        if "production_quality" in atom.get("feature_tags", [])
    ]
    required_states = [
        "initial state before interaction",
        "primary interaction or trigger moment",
        "feedback/reward moment",
        "resolved state after the feature changes game state",
    ]
    return {
        "quality_profile": feature_spec.get("quality_profile", {}),
        "required_screenshots": [
            "feature_initial",
            "feature_feedback",
            "feature_resolved",
        ],
        "required_visual_review_points": [
            "important state is visually prominent",
            "player action has immediate confirmation",
            "cause and effect are understandable from the screenshot sequence",
            "interactive elements have affordance, focus, hover, selected, or disabled states where relevant",
            "visual effects or transitions are authored enough to avoid placeholder/debug presentation",
            "text and UI layout are readable without overlap",
        ],
        "required_runtime_states": required_states,
        "quality_atom_ids": [atom.get("id", "") for atom in quality_atoms],
        "blocking": True,
    }


def compile_codex_tasks_from_feature_spec(feature_spec: dict[str, Any], concept: dict[str, Any]) -> list[str]:
    tasks = ordered_unique(
        [
            atom.get("evidence_requirements", {}).get("codex_task", "")
            for atom in feature_spec.get("atoms", [])
            if atom.get("required", True)
        ]
    )
    events = ordered_unique(
        [
            event
            for atom in feature_spec.get("atoms", [])
            for event in atom.get("evidence_requirements", {}).get("telemetry_events", [])
        ]
    )
    metrics = ordered_unique(
        [
            metric
            for atom in feature_spec.get("atoms", [])
            for metric in atom.get("evidence_requirements", {}).get("telemetry_metrics", [])
        ]
    )
    states = [
        state
        for atom in feature_spec.get("atoms", [])
        for state in atom.get("evidence_requirements", {}).get("telemetry_states", [])
    ]
    if events:
        tasks.append("Emit telemetry events for " + ", ".join(events) + ".")
    if metrics:
        tasks.append("Emit telemetry metrics for " + ", ".join(metrics) + ".")
    if states:
        state_text = ", ".join(f"{item.get('state')}={item.get('value')}" for item in states)
        tasks.append("Emit telemetry states for " + state_text + ".")
    if (feature_spec.get("quality_profile") or {}).get("mode") == "production":
        tasks.append(
            "Treat visual feedback, UI/UX clarity, player feedback, polish, and screenshot composition as required production work, not optional cleanup."
        )
        tasks.append(
            "Capture or support screenshots for initial, interaction, feedback, and resolved states so reviewers can judge readability and polish."
        )
    tasks.append("Expose stable runtime nodes and HUD text matching the generated playtest assertions.")
    tasks.append("Do not record acceptance until Sight Creative has analyzed Godot Sight evidence and human taste has reviewed accepted directions.")
    return tasks


def compile_atom_task_map(feature_spec: dict[str, Any]) -> dict[str, str]:
    return {
        atom.get("id", ""): atom.get("evidence_requirements", {}).get("codex_task", "")
        for atom in feature_spec.get("atoms", [])
        if atom.get("id")
    }


def compile_spec_coverage(
    feature_spec: dict[str, Any],
    codex_tasks: list[str],
    evidence_contract: dict[str, Any],
) -> dict[str, Any]:
    playtest_assertions_by_atom = {
        atom.get("id", ""): atom.get("evidence_requirements", {}).get("playtest_assertions", [])
        for atom in feature_spec.get("atoms", [])
    }
    coverage: dict[str, Any] = {}
    missing: list[dict[str, str]] = []
    task_text = "\n".join(codex_tasks)
    required_events = set(evidence_contract.get("telemetry_events", []))
    required_nodes = set(evidence_contract.get("required_nodes", []))
    for atom in feature_spec.get("atoms", []):
        atom_id = atom.get("id", "")
        requirements = atom.get("evidence_requirements", {})
        atom_missing: list[str] = []
        codex_task = requirements.get("codex_task", "")
        if not codex_task or codex_task not in task_text:
            atom_missing.append("codex_task")
        if not requirements.get("runtime_evidence"):
            atom_missing.append("runtime_evidence")
        if atom.get("kind") in {"experience", "visual_design", "ux", "polish", "evidence"} and "screenshot" not in requirements.get("runtime_evidence", []):
            atom_missing.append("visual_evidence")
        if not requirements.get("playtest_assertions"):
            atom_missing.append("playtest_assertions")
        visible_nodes = set(requirements.get("visible_nodes", []))
        if visible_nodes and not visible_nodes.intersection(required_nodes):
            atom_missing.append("visible_node")
        telemetry_events = set(requirements.get("telemetry_events", []))
        if telemetry_events and not telemetry_events.issubset(required_events):
            atom_missing.append("telemetry_events")
        coverage[atom_id] = {
            "status": "covered" if not atom_missing else "missing",
            "missing": atom_missing,
            "label": atom.get("label", atom_id),
            "codex_task": codex_task,
            "playtest_assertions": playtest_assertions_by_atom.get(atom_id, []),
            "telemetry_events": sorted(telemetry_events),
            "visible_nodes": sorted(visible_nodes),
        }
        for item in atom_missing:
            missing.append({"atom_id": atom_id, "missing": item})
    return {
        "status": "covered" if not missing else "missing",
        "atoms": coverage,
        "missing_required_atoms": missing,
    }


def compile_playtest_and_playwrite_from_feature_spec(
    experiment_id: str,
    scene_path: str,
    feature_spec: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    tags = set(feature_spec.get("feature_tags", []))
    atom_ids = {atom.get("id", "") for atom in feature_spec.get("atoms", [])}
    needs_replay = bool(tags.intersection({"movement", "aim", "fire", "combat_target", "pickup_resource", "level_up", "upgrade_choice", "weapon_upgrade", "enemy_wave"}))
    steps: list[dict[str, Any]] = [
        {"wait_ms": 150},
        {"assert_node_exists": {"path": "/root/Main"}},
    ]
    for node in required_nodes_for_playtest(feature_spec):
        steps.append({"assert_node_exists": {"path": node}})
    if "ui.enemy_health_bar" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/Enemies/Enemy01/HealthText", "text": "Enemy HP"}})
    if "resource.xp" in atom_ids or "ui.xp_level_hud" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/XPLabel", "text": "XP:"}})
    if "progression.player_level_up" in atom_ids or "ui.xp_level_hud" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/LevelLabel", "text": "Level: 1"}})
    if "content.weapon_upgrade_pool" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/UpgradeDeckLabel", "text": "Upgrade pool: 20"}})
    if "mechanic.weapon_upgrade_apply" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/WeaponLabel", "text": "Weapon:"}})
    if "system.enemy_wave" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/WaveLabel", "text": "Wave: 1"}})
    if needs_replay:
        steps.append({"playwrite_replay": {"file": f"{experiment_id}.playwrite.yml"}})
    if "control.player_movement" in atom_ids:
        steps.extend(
            [
                {"assert_position_changed": {"path": "/root/Main/PlayerMarker", "within_ms": 1000, "min_delta": 6.0}},
                {"assert_text_contains": {"path": "/root/Main/HUD/StatusLabel", "text": "Moved: yes"}},
            ]
        )
    if "mechanic.right_click_fire" in atom_ids:
        expected_shots = "Shots: 3" if "mechanic.xp_drop" in atom_ids else "Shots: 1"
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/FireLabel", "text": expected_shots}})
    if "mechanic.enemy_damage_defeat" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/Enemies/Enemy01/HealthText", "text": "Defeated"}})
    if "mechanic.xp_drop" in atom_ids:
        steps.append({"assert_node_exists": {"path": "/root/Main/XPDrops/XPDrop01"}})
    if "mechanic.xp_pickup" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/XPDrops/XPDrop03/XPText", "text": "collected"}})
    if "resource.xp" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/XPLabel", "text": "Total: 3"}})
    if "progression.player_level_up" in atom_ids:
        steps.append({"assert_text_contains": {"path": "/root/Main/HUD/LevelLabel", "text": "Level: 2"}})
    if "progression.weapon_upgrade_choice" in atom_ids:
        steps.extend(
            [
                {"assert_text_contains": {"path": "/root/Main/HUD/UpgradePanel/Title", "text": "Chosen:"}},
                {"assert_text_contains": {"path": "/root/Main/HUD/UpgradePanel/Card1", "text": "Rapid Barrel"}},
                {"assert_text_contains": {"path": "/root/Main/HUD/UpgradePanel/Card2", "text": "Heavy Rounds"}},
                {"assert_text_contains": {"path": "/root/Main/HUD/UpgradePanel/Card3", "text": "Piercing Shot"}},
            ]
        )
    if "mechanic.weapon_upgrade_apply" in atom_ids:
        steps.extend(
            [
                {"assert_text_contains": {"path": "/root/Main/HUD/UpgradeCountLabel", "text": "Upgrades: 1"}},
                {"assert_text_contains": {"path": "/root/Main/HUD/WeaponLabel", "text": "Damage: 2"}},
            ]
        )
    if "system.enemy_wave" in atom_ids:
        steps.extend(
            [
                {"assert_text_contains": {"path": "/root/Main/HUD/WaveLabel", "text": "Wave: 2"}},
                {"assert_node_exists": {"path": "/root/Main/Enemies/Enemy04"}},
            ]
        )
    steps.extend(telemetry_assertion_steps(feature_spec))
    steps.append({"screenshot": {"name": screenshot_name(feature_spec)}})

    playtest = {
        "name": experiment_id,
        "scene": scene_path,
        "timeout_ms": 25000 if "level_up" in tags else 20000,
        "steps": steps,
    }
    playwrite = compile_playwrite_for_feature_spec(experiment_id, scene_path, feature_spec) if needs_replay else None
    if playwrite is not None:
        playtest["promotion"] = {"source_playwrite": f"{experiment_id}.playwrite.yml"}
    return playtest, playwrite


def required_nodes_for_playtest(feature_spec: dict[str, Any]) -> list[str]:
    dynamic_spawn_atom_ids = {"mechanic.xp_drop", "mechanic.xp_pickup"}
    nodes = [
        node
        for atom in feature_spec.get("atoms", [])
        if atom.get("id") not in dynamic_spawn_atom_ids
        for node in atom.get("evidence_requirements", {}).get("visible_nodes", [])
    ]
    return ordered_unique(nodes)


def telemetry_assertion_steps(feature_spec: dict[str, Any]) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    events = ordered_unique(
        [
            event
            for atom in feature_spec.get("atoms", [])
            for event in atom.get("evidence_requirements", {}).get("telemetry_events", [])
        ]
    )
    for event in events:
        minimum = 3 if event in {"enemy_hit", "enemy_defeated", "xp_drop_spawned", "xp_picked_up"} else 2 if event == "enemy_wave_started" else 1
        steps.append({"assert_event_count": {"event": event, "min": minimum}})
    sequence = [
        event
        for event in [
            "aim_updated",
            "player_position_changed",
            "movement_feedback_shown",
            "right_click_fired",
            "enemy_defeated",
            "xp_picked_up",
            "player_leveled_up",
            "upgrade_choices_presented",
            "upgrade_card_chosen",
            "weapon_upgraded",
            "enemy_wave_started",
        ]
        if event in events
    ]
    if len(sequence) > 1:
        steps.append({"assert_event_sequence": {"events": sequence}})
    metrics = ordered_unique(
        [
            metric
            for atom in feature_spec.get("atoms", [])
            for metric in atom.get("evidence_requirements", {}).get("telemetry_metrics", [])
        ]
    )
    for metric in metrics:
        minimum = (
            20
            if metric == "upgrade_pool_size"
            else 3
            if metric in {"xp_total", "upgrade_choices_available"}
            else 2
            if metric in {"player_level", "weapon_damage", "current_wave"}
            else 1
        )
        steps.append({"assert_metric_range": {"metric": metric, "min": minimum}})
    states = [
        state
        for atom in feature_spec.get("atoms", [])
        for state in atom.get("evidence_requirements", {}).get("telemetry_states", [])
    ]
    for state in states:
        steps.append({"assert_state_entered": {"state": state.get("state"), "value": state.get("value")}})
    return steps


def screenshot_name(feature_spec: dict[str, Any]) -> str:
    tags = set(feature_spec.get("feature_tags", []))
    if {"upgrade_choice", "weapon_upgrade", "enemy_wave"} & tags:
        return "after_upgrade_choice_wave"
    if {"loot_drop", "pickup_resource", "level_up"} & tags:
        return "after_enemy_xp_level_up"
    if {"aim", "fire"} & tags:
        return "after_move_aim_fire"
    if "movement" in tags:
        return "after_movement"
    return "feature_state"


def compile_playwrite_for_feature_spec(
    experiment_id: str,
    scene_path: str,
    feature_spec: dict[str, Any],
) -> dict[str, Any]:
    tags = set(feature_spec.get("feature_tags", []))
    if {"loot_drop", "pickup_resource", "level_up"} & tags:
        events: list[dict[str, Any]] = [
            {"wait_ms": 100},
            {"pointer_path": {"x": 276, "y": 96, "drag": False}},
            {"wait_ms": 50},
            {"key": {"physical_keycode": 87, "keycode": 87, "key_label": "W", "pressed": True}},
            {"key": {"physical_keycode": 68, "keycode": 68, "key_label": "D", "pressed": True}},
            {"wait_ms": 420},
            {"key": {"physical_keycode": 87, "keycode": 87, "key_label": "W", "pressed": False}},
            {"key": {"physical_keycode": 68, "keycode": 68, "key_label": "D", "pressed": False}},
            {"wait_ms": 80},
        ]
        for x, y in ((276, 96), (344, 144), (412, 96)):
            events.extend(
                [
                    {"pointer_path": {"x": x, "y": y, "drag": False}},
                    {"wait_ms": 40},
                    {"mouse_click": {"x": x, "y": y, "button": "right", "pressed": True}},
                    {"mouse_click": {"x": x, "y": y, "button": "right", "pressed": False}},
                    {"wait_ms": 160},
                ]
            )
    else:
        events = [
            {"wait_ms": 100},
            {"pointer_path": {"x": 420, "y": 160, "drag": False}},
            {"wait_ms": 50},
            {"key": {"physical_keycode": 87, "keycode": 87, "key_label": "W", "pressed": True}},
            {"key": {"physical_keycode": 68, "keycode": 68, "key_label": "D", "pressed": True}},
            {"wait_ms": 420},
            {"key": {"physical_keycode": 87, "keycode": 87, "key_label": "W", "pressed": False}},
            {"key": {"physical_keycode": 68, "keycode": 68, "key_label": "D", "pressed": False}},
            {"wait_ms": 80},
            {"mouse_click": {"x": 420, "y": 160, "button": "right", "pressed": True}},
            {"mouse_click": {"x": 420, "y": 160, "button": "right", "pressed": False}},
            {"wait_ms": 80},
        ]
    if {"upgrade_choice", "weapon_upgrade"} & tags:
        events.extend(
            [
                {"wait_ms": 250},
                {"mouse_click": {"x": 420, "y": 124, "button": "left", "pressed": True}},
                {"mouse_click": {"x": 420, "y": 124, "button": "left", "pressed": False}},
                {"wait_ms": 250},
            ]
        )
    return {
        "schema_version": "1",
        "name": experiment_id,
        "scene": scene_path,
        "replay_environment": {"viewport": {"width": 1152, "height": 648}},
        "events": events,
    }


def compile_evidence_contract(feature_kind: str, concept: dict[str, Any]) -> dict[str, Any]:
    common = {
        "telemetry_required": True,
        "telemetry_events": ["experiment_started", "mechanic_triggered", "feedback_shown"],
        "required_nodes": ["/root/Main"],
        "required_claims": [
            "project verifies",
            "target scene launches",
            "scene tree and screenshot evidence are captured",
            "deterministic feature playtest passes",
        ],
        "failure_criteria": [
            "project fails to verify",
            "target scene fails to launch",
            "playtest does not assert the requested feature behavior",
        ],
    }
    if feature_kind in {"movement", "twin_stick_or_combat_movement"}:
        common["required_nodes"].extend(["/root/Main/PlayerMarker"])
        common["required_claims"].extend(
            [
                "player position changes after replayed movement input",
                "movement is asserted in the same playtest that captures screenshot evidence",
            ]
        )
        common["telemetry_events"].extend(["player_position_changed", "movement_feedback_shown"])
    if feature_kind == "twin_stick_or_combat_movement":
        common["required_nodes"].extend(["/root/Main/AimLine", "/root/Main/AimReticle", "/root/Main/FirePulse"])
        common["required_claims"].extend(
            [
                "aim state reflects replayed pointer coordinate",
                "right click produces observable fire state",
                "movement, aim, and fire are proven in one runtime evidence bundle",
            ]
        )
        common["telemetry_events"].extend(["aim_updated", "right_click_fired", "shot_feedback_visible"])
    if feature_kind == "ui_onboarding":
        common["required_claims"].extend(["instructional UI is visible", "onboarding feedback is captured in a screenshot"])
        common["telemetry_events"].extend(["tutorial_prompt_shown", "tutorial_feedback_shown"])
    common["knowledge_refs"] = concept.get("knowledge_refs", [])
    common["evidence_hooks"] = concept.get("evidence_hooks", [])
    common["failure_modes"] = concept.get("failure_modes", [])
    return common


def compile_codex_tasks(feature_kind: str, concept: dict[str, Any]) -> list[str]:
    if feature_kind == "twin_stick_or_combat_movement":
        return [
            "Implement smooth W/A/S/D movement on a visible player marker.",
            "Implement independent mouse/pointer aim with visible aim line and reticle.",
            "Implement right-click fire feedback that remains visible long enough for screenshot evidence.",
            "Emit telemetry events for experiment_started, mechanic_triggered, player_position_changed, movement_feedback_shown, aim_updated, right_click_fired, feedback_shown, and shot_feedback_visible.",
            "Emit telemetry metric player_speed and state combat_phase=firing_feedback during the interaction.",
            "Expose stable HUD or scene state that the playtest can assert after replay.",
            "Do not record acceptance until Sight Creative has analyzed Godot Sight evidence.",
        ]
    if feature_kind == "movement":
        return [
            "Implement the smallest visible movement mechanic from the selected concept.",
            "Expose a stable player node position for Godot Sight assertions.",
            "Add durable feedback visible in a screenshot after movement input.",
            "Emit telemetry event player_position_changed and metric player_speed during movement.",
        ]
    if feature_kind == "ui_onboarding":
        return [
            "Implement the smallest onboarding/UI prompt from the selected concept.",
            "Expose visible UI nodes and text that can be asserted by Godot Sight.",
            "Capture feedback state after the player interaction.",
        ]
    return [
        "Implement the smallest playable slice described by the selected concept.",
        "Expose runtime-visible state for Godot Sight assertions.",
        "Keep scope narrow enough for one deterministic playtest.",
    ]


def compile_playtest_and_playwrite(
    experiment_id: str,
    scene_path: str,
    feature_kind: str,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    if feature_kind == "twin_stick_or_combat_movement":
        playwrite_name = experiment_id
        playtest = {
            "name": experiment_id,
            "scene": scene_path,
            "timeout_ms": 20000,
            "promotion": {"source_playwrite": f"{experiment_id}.playwrite.yml"},
            "steps": [
                {"wait_ms": 150},
                {"assert_node_exists": {"path": "/root/Main"}},
                {"assert_node_exists": {"path": "/root/Main/PlayerMarker"}},
                {"assert_node_exists": {"path": "/root/Main/AimLine"}},
                {"assert_node_exists": {"path": "/root/Main/FirePulse"}},
                {"playwrite_replay": {"file": f"{experiment_id}.playwrite.yml"}},
                {
                    "assert_position_changed": {
                        "path": "/root/Main/PlayerMarker",
                        "within_ms": 1000,
                        "min_delta": 6.0,
                    }
                },
                {"assert_text_contains": {"path": "/root/Main/HUD/StatusLabel", "text": "Moved: yes"}},
                {"assert_text_contains": {"path": "/root/Main/HUD/FireLabel", "text": "Shots: 1"}},
                {"assert_event_count": {"event": "player_position_changed", "min": 1}},
                {"assert_event_count": {"event": "movement_feedback_shown", "min": 1}},
                {"assert_event_count": {"event": "right_click_fired", "min": 1}},
                {
                    "assert_event_sequence": {
                        "events": [
                            "aim_updated",
                            "player_position_changed",
                            "movement_feedback_shown",
                            "right_click_fired",
                            "shot_feedback_visible",
                        ]
                    }
                },
                {"assert_metric_range": {"metric": "player_speed", "min": 1}},
                {"assert_state_entered": {"state": "combat_phase", "value": "firing_feedback"}},
                {"screenshot": {"name": "after_move_aim_fire"}},
            ],
        }
        playwrite = {
            "schema_version": "1",
            "name": playwrite_name,
            "scene": scene_path,
            "replay_environment": {"viewport": {"width": 1152, "height": 648}},
            "events": [
                {"wait_ms": 100},
                {"pointer_path": {"x": 420, "y": 160, "drag": False}},
                {"wait_ms": 50},
                {"key": {"physical_keycode": 87, "keycode": 87, "key_label": "W", "pressed": True}},
                {"key": {"physical_keycode": 68, "keycode": 68, "key_label": "D", "pressed": True}},
                {"wait_ms": 420},
                {"key": {"physical_keycode": 87, "keycode": 87, "key_label": "W", "pressed": False}},
                {"key": {"physical_keycode": 68, "keycode": 68, "key_label": "D", "pressed": False}},
                {"wait_ms": 80},
                {"mouse_click": {"x": 420, "y": 160, "button": "right", "pressed": True}},
                {"mouse_click": {"x": 420, "y": 160, "button": "right", "pressed": False}},
                {"wait_ms": 80},
            ],
        }
        return playtest, playwrite
    if feature_kind == "movement":
        playtest = {
            "name": experiment_id,
            "scene": scene_path,
            "timeout_ms": 15000,
            "steps": [
                {"wait_ms": 150},
                {"assert_node_exists": {"path": "/root/Main"}},
                {"assert_node_exists": {"path": "/root/Main/PlayerMarker"}},
                {"input_action": {"action": "ui_right", "duration_ms": 250}},
                {"assert_position_changed": {"path": "/root/Main/PlayerMarker", "within_ms": 1000, "min_delta": 4.0}},
                {"assert_event_count": {"event": "player_position_changed", "min": 1}},
                {"assert_event_count": {"event": "movement_feedback_shown", "min": 1}},
                {"assert_metric_range": {"metric": "player_speed", "min": 1}},
                {"screenshot": {"name": "after_movement"}},
            ],
        }
        return playtest, None
    playtest = {
        "name": experiment_id,
        "scene": scene_path,
        "timeout_ms": 10000,
        "steps": [
            {"wait_ms": 150},
            {"assert_node_exists": {"path": "/root/Main"}},
            {"screenshot": {"name": "feature_state"}},
        ],
    }
    return playtest, None


def latest_experiment(root: Path, experiment_id: str | None = None) -> dict[str, Any]:
    experiments_dir = root / "experiments"
    if experiment_id:
        path = experiments_dir / f"{experiment_id}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Experiment not found: {experiment_id}")
        return yaml.safe_load(path.read_text(encoding="utf8"))
    paths = sorted(experiments_dir.glob("*.yaml"), key=lambda item: item.stat().st_mtime)
    if not paths:
        raise FileNotFoundError("No compiled experiment exists for this session.")
    return yaml.safe_load(paths[-1].read_text(encoding="utf8"))


def run_godot_sight_evidence(project: str, experiment: dict[str, Any]) -> dict[str, Any]:
    project_dir = Path(project).expanduser().resolve()
    experiment_id = experiment["experiment_id"]
    scene_path = experiment.get("scene", {}).get("path", "res://main.tscn")
    playtest_file = project_dir / "playtests" / "creative" / f"{experiment_id}.yml"
    try:
        from godot_sight_supervisor.logs import run_logs
        from godot_sight_supervisor.playtest import run_playtest
        from godot_sight_supervisor.report import run_report_latest
        from godot_sight_supervisor.run_stop import run_project, stop_project
        from godot_sight_supervisor.scene_tree import run_scene_tree
        from godot_sight_supervisor.screenshot import run_screenshot
        from godot_sight_supervisor.telemetry import run_telemetry_get
        from godot_sight_supervisor.verify import run_verify
    except ImportError as exc:
        return {
            "schema_version": "sight.evidence_bundle.v1",
            "session_id": experiment["session_id"],
            "experiment_id": experiment_id,
            "created_at": now_iso(),
            "godot_sight": {},
            "functional_findings": {"status": "failed", "reason": f"Godot Sight supervisor unavailable: {exc}"},
            "artifacts": {},
            "errors": [{"category": "missing_dependency", "message": str(exc)}],
        }

    responses: dict[str, Any] = {}
    artifacts: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []

    stop_project(str(project_dir))
    responses["verify_project"] = run_verify(str(project_dir), timeout_ms=15000)
    if responses["verify_project"].get("status") == "success":
        responses["run_scene"] = run_project(str(project_dir), scene_path, timeout_ms=15000)
        if responses["run_scene"].get("status") == "success":
            responses["scene_tree"] = run_scene_tree(str(project_dir), timeout_ms=10000)
            responses["screenshot"] = run_screenshot(str(project_dir), timeout_ms=10000)
            if playtest_file.exists():
                responses["playtest"] = run_playtest(
                    str(project_dir),
                    str(playtest_file),
                    timeout_ms=30000,
                )
            else:
                errors.append(
                    {
                        "category": "missing_artifact",
                        "message": f"Compiled playtest not found: {playtest_file}",
                        "suggested_next_action": "Run creative_experiment_compile again.",
                    }
                )
            responses["telemetry"] = run_telemetry_get(
                str(project_dir),
                timeout_ms=10000,
                session_id=experiment.get("session_id"),
                experiment_id=experiment_id,
            )
            responses["logs"] = run_logs(str(project_dir), tail=200)
            responses["latest_report"] = run_report_latest(str(project_dir))
        else:
            errors.extend(responses["run_scene"].get("errors", []))
    else:
        errors.extend(responses["verify_project"].get("errors", []))
    responses["stop"] = stop_project(str(project_dir))

    for name, response in responses.items():
        evidence = response.get("evidence") or {}
        if evidence:
            artifacts[name] = evidence

    return {
        "schema_version": "sight.evidence_bundle.v1",
        "session_id": experiment["session_id"],
        "experiment_id": experiment_id,
        "created_at": now_iso(),
        "godot_sight": summarize_godot_sight_responses(responses),
        "functional_findings": functional_findings(experiment, responses, errors),
        "artifacts": artifacts,
        "errors": errors,
    }


def summarize_godot_sight_responses(responses: dict[str, Any]) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    for name, response in responses.items():
        item: dict[str, Any] = {
            "status": response.get("status"),
            "command": response.get("command"),
            "errors": response.get("errors", []),
            "warnings": response.get("warnings", []),
        }
        data = response.get("data") or {}
        if name == "playtest":
            playtest_result = data.get("playtest_result") or {}
            item["playtest_status"] = playtest_result.get("status")
            item["assertions"] = playtest_result.get("assertions", [])
            item["screenshots"] = playtest_result.get("screenshots", [])
            item["failed_step"] = playtest_result.get("failed_step")
        if name == "scene_tree":
            item["root"] = (data.get("scene_tree") or {}).get("root", {}).get("path")
        if name == "screenshot":
            item["screenshot"] = data.get("screenshot")
        if name == "telemetry_clear":
            item["cleared"] = data.get("cleared")
        if name == "telemetry":
            trace = data.get("telemetry_trace") or {}
            events = trace.get("events") or []
            metrics = trace.get("metrics") or []
            states = trace.get("states") or []
            item["run_id"] = trace.get("run_id")
            item["event_count"] = len(events)
            item["metric_count"] = len(metrics)
            item["state_count"] = len(states)
            item["event_names"] = sorted({str(event.get("name")) for event in events if event.get("name")})
            item["metric_names"] = sorted({str(metric.get("name")) for metric in metrics if metric.get("name")})
            item["state_names"] = sorted({str(state.get("name")) for state in states if state.get("name")})
            item["trace_file"] = (response.get("evidence") or {}).get("trace_file")
        summary[name] = item
    return summary


def functional_findings(experiment: dict[str, Any], responses: dict[str, Any], errors: list[dict[str, Any]]) -> dict[str, Any]:
    playtest = responses.get("playtest", {}).get("data", {}).get("playtest_result", {})
    assertions = playtest.get("assertions", [])
    assertion_kinds = {item.get("kind") for item in assertions}
    required_claims = experiment.get("evidence_contract", {}).get("required_claims", [])
    required_events = experiment.get("telemetry_requirements", {}).get("required_events") or experiment.get("evidence_contract", {}).get("telemetry_events", [])
    telemetry_response = responses.get("telemetry", {})
    telemetry_trace = telemetry_response.get("data", {}).get("telemetry_trace") or {}
    telemetry_events = telemetry_trace.get("events") or []
    telemetry_event_names = {str(item.get("name")) for item in telemetry_events if item.get("name")}
    missing: list[str] = []
    if responses.get("verify_project", {}).get("status") != "success":
        missing.append("project verification did not pass")
    if responses.get("run_scene", {}).get("status") != "success":
        missing.append("scene did not launch")
    if responses.get("screenshot", {}).get("status") != "success":
        missing.append("screenshot evidence missing")
    if playtest.get("status") != "success":
        missing.append("feature playtest did not pass")
    if experiment.get("runtime_evidence", {}).get("get_telemetry", False) and telemetry_response.get("status") != "success":
        missing.append("telemetry trace was not collected")
    missing_events = sorted(str(event) for event in required_events if str(event) not in telemetry_event_names)
    if missing_events:
        missing.append("telemetry events missing: " + ", ".join(missing_events))
    if "player position changes" in " ".join(required_claims) and "assert_position_changed" not in assertion_kinds:
        missing.append("movement was not asserted by playtest")
    if "right click produces" in " ".join(required_claims):
        fire_asserted = any("Shots:" in str(item.get("expected_substring", "")) for item in assertions)
        if not fire_asserted:
            missing.append("fire state was not asserted by playtest")
    telemetry_assertions = {
        "assert_event_count",
        "assert_event_sequence",
        "assert_metric_range",
        "assert_state_entered",
    }
    if required_events and assertion_kinds.isdisjoint(telemetry_assertions):
        missing.append("telemetry was collected but not asserted by playtest")
    for atom_id, coverage in (experiment.get("spec_coverage", {}).get("atoms") or {}).items():
        label = coverage.get("label") or atom_id
        atom_claim = f"feature atom proven: {label}"
        expected_assertions = {
            assertion
            for assertion in coverage.get("playtest_assertions", [])
            if assertion not in {"playwrite_replay", "screenshot"}
        }
        if expected_assertions and assertion_kinds.isdisjoint(expected_assertions):
            missing.append(atom_claim)
            continue
        expected_events = set(coverage.get("telemetry_events", []))
        if expected_events and not expected_events.issubset(telemetry_event_names):
            missing.append(atom_claim)
    proven = [claim for claim in required_claims if claim not in missing]
    if telemetry_response.get("status") == "success":
        proven.append("telemetry trace collected")
        proven.extend(f"telemetry event observed: {name}" for name in sorted(telemetry_event_names))
    return {
        "status": "success" if not missing and not errors else "failed",
        "proven": proven,
        "missing_or_unproven": missing,
        "assertion_kinds": sorted(kind for kind in assertion_kinds if kind),
        "telemetry": {
            "status": telemetry_response.get("status"),
            "event_count": len(telemetry_events),
            "event_names": sorted(telemetry_event_names),
            "missing_events": missing_events,
            "trace_file": (telemetry_response.get("evidence") or {}).get("trace_file"),
        },
    }


def analyze_evidence_bundle(session_id: str, experiment: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    findings = evidence.get("functional_findings") or {}
    missing = findings.get("missing_or_unproven") or []
    godot_sight = evidence.get("godot_sight") or {}
    playtest = godot_sight.get("playtest") or {}
    telemetry = findings.get("telemetry") or {}
    screenshots = playtest.get("screenshots") or []
    return {
        "schema_version": "sight.evidence_analysis.v1",
        "session_id": session_id,
        "experiment_id": experiment["experiment_id"],
        "created_at": now_iso(),
        "functional_status": findings.get("status", "failed"),
        "proven_claims": findings.get("proven", []),
        "unproven_claims": missing,
        "runtime_sources": sorted(godot_sight.keys()),
        "screenshots": screenshots,
        "telemetry": {
            "status": telemetry.get("status"),
            "event_count": telemetry.get("event_count", 0),
            "event_names": telemetry.get("event_names", []),
            "missing_events": telemetry.get("missing_events", []),
            "trace_file": telemetry.get("trace_file"),
        },
        "confidence": "runtime_verified" if findings.get("status") == "success" else "inconclusive",
        "recommendation": "iterate" if missing else "mda_review",
    }


def build_mda_analysis(session_id: str, experiment: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    unproven = evidence.get("unproven_claims") or []
    telemetry = evidence.get("telemetry") or {}
    telemetry_events = telemetry.get("event_names") or []
    recommendation = "iterate" if unproven else "accept"
    if evidence.get("confidence") != "runtime_verified":
        recommendation = "iterate"
    return {
        "schema_version": "sight.mda_analysis.v1",
        "session_id": session_id,
        "experiment_id": experiment["experiment_id"],
        "created_at": now_iso(),
        "intended_aesthetics": experiment.get("target_aesthetics", {}),
        "implemented_mechanics": experiment.get("implementation_plan", {}).get("codex_tasks", []),
        "predicted_dynamics": [experiment.get("hypothesis", "")],
        "observed_dynamics": [
            *evidence.get("proven_claims", []),
            *[f"telemetry event: {name}" for name in telemetry_events],
        ],
        "aesthetic_confidence": {
            "functional": 0.85 if not unproven else 0.35,
            "feel": 0.45 if telemetry_events else 0.25,
            "human_taste": 0.0,
        },
        "telemetry_coverage": telemetry,
        "mismatches": unproven or ["Human taste and player-feel still require explicit review before final acceptance."],
        "recommendation": recommendation,
    }


def build_reframe_proposal(session_id: str, experiment: dict[str, Any], mda: dict[str, Any]) -> dict[str, Any]:
    mismatch = "; ".join(mda.get("mismatches", [])[:3]) or "Evidence did not support the original frame strongly enough."
    return {
        "schema_version": "sight.reframe_proposal.v1",
        "reframe_id": f"reframe_{experiment['experiment_id']}",
        "session_id": session_id,
        "source_experiment_id": experiment["experiment_id"],
        "original_frame": experiment.get("hypothesis", ""),
        "observed_anomaly": mismatch,
        "failed_assumptions": mda.get("mismatches", []),
        "new_frame": "Make the evidence gap itself the next design question.",
        "new_design_question": "What minimum playable state would prove the requested behavior and player value in one runtime evidence bundle?",
        "next_experiments": [
            "Compile a stricter playtest that asserts behavior, feedback, and screenshot state together.",
            "Add telemetry for the mechanic trigger, consequence, and feedback.",
            "Capture a human Playwrite before recording accepted taste.",
        ],
    }


def decision_evidence_summary(root: Path, experiment_id: str, mda: dict[str, Any]) -> dict[str, Any]:
    evidence = read_optional_json(root / "evidence" / f"{experiment_id}.analysis.json")
    return {
        "experiment_id": experiment_id,
        "functional_status": evidence.get("functional_status"),
        "confidence": evidence.get("confidence"),
        "mda_recommendation": mda.get("recommendation"),
        "unproven_claims": evidence.get("unproven_claims", []),
        "telemetry": evidence.get("telemetry", {}),
        "human_taste_reviewed": False,
    }


def next_steps_for_status(status: str, mda: dict[str, Any] | None = None) -> list[str]:
    if status == "accepted":
        return ["Proceed only after explicit human taste approval is recorded."]
    if status == "iterate" and (mda or {}).get("recommendation") == "accept":
        return ["Request explicit human taste review; record accepted only with accepted_by=human."]
    if status == "reframe":
        return ["Run creative_reframe_suggest output as the next design brief."]
    if status == "rejected":
        return ["Record the failed assumptions and select another frontier concept."]
    return ["Patch the implementation or evidence contract, then rerun creative_experiment_run."]


def decision_status_from_recommendation(status: str) -> str:
    return {
        "accept": "iterate",
        "accepted": "accepted",
        "reject": "rejected",
        "rejected": "rejected",
        "iterate": "iterate",
        "reframe": "reframe",
    }.get(status, "iterate")


def render_evidence_summary(analysis: dict[str, Any]) -> str:
    telemetry = analysis.get("telemetry") or {}
    return "\n".join(
        [
            f"# Evidence Analysis: {analysis['experiment_id']}",
            "",
            f"Functional status: {analysis['functional_status']}",
            f"Confidence: {analysis['confidence']}",
            "",
            "## Proven Claims",
            *[f"- {claim}" for claim in analysis.get("proven_claims", [])],
            "",
            "## Unproven Claims",
            *[f"- {claim}" for claim in analysis.get("unproven_claims", [])],
            "",
            "## Telemetry",
            f"- Status: {telemetry.get('status')}",
            f"- Events: {telemetry.get('event_count', 0)}",
            *[f"- Event: {name}" for name in telemetry.get("event_names", [])],
            *[f"- Missing event: {name}" for name in telemetry.get("missing_events", [])],
            "",
        ]
    )


def render_mda_markdown(mda: dict[str, Any]) -> str:
    telemetry = mda.get("telemetry_coverage") or {}
    return "\n".join(
        [
            f"# MDA Analysis: {mda['experiment_id']}",
            "",
            f"Recommendation: {mda['recommendation']}",
            "",
            "## Mechanics",
            *[f"- {item}" for item in mda.get("implemented_mechanics", [])],
            "",
            "## Observed Dynamics",
            *[f"- {item}" for item in mda.get("observed_dynamics", [])],
            "",
            "## Mismatches",
            *[f"- {item}" for item in mda.get("mismatches", [])],
            "",
            "## Telemetry Coverage",
            f"- Status: {telemetry.get('status')}",
            f"- Events: {telemetry.get('event_count', 0)}",
            *[f"- Event: {name}" for name in telemetry.get("event_names", [])],
            "",
        ]
    )


def render_reframe_markdown(reframe: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# Reframe Proposal: {reframe['reframe_id']}",
            "",
            f"Original frame: {reframe['original_frame']}",
            f"Observed anomaly: {reframe['observed_anomaly']}",
            f"New frame: {reframe['new_frame']}",
            f"New design question: {reframe['new_design_question']}",
            "",
            "## Next Experiments",
            *[f"- {item}" for item in reframe.get("next_experiments", [])],
            "",
        ]
    )


def render_decision_markdown(decision: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# Design Decision: {decision['decision_id']}",
            "",
            f"Status: {decision['status']}",
            f"Accepted by: {decision['accepted_by']}",
            f"Experiment: {decision['experiment_id']}",
            "",
            "## Evidence Summary",
            f"- Functional status: {decision['evidence_summary'].get('functional_status')}",
            f"- Confidence: {decision['evidence_summary'].get('confidence')}",
            f"- Telemetry events: {decision['evidence_summary'].get('telemetry', {}).get('event_count', 0)}",
            f"- Human taste reviewed: {decision['evidence_summary'].get('human_taste_reviewed')}",
            "",
            "## Reasoning",
            *[f"- {item}" for item in decision.get("reasoning", [])],
            "",
        ]
    )


def read_optional_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return read_json(path)


def load_manifest(project: str, session_id: str) -> dict[str, Any]:
    path = manifest_path(project, session_id)
    if not path.exists():
        raise FileNotFoundError(f"Creative session not found: {session_id}")
    return read_json(path)


def resolve_session_id(project: str, session_id: str | None) -> str | None:
    return session_id or latest_session_id(project)


def blocked(command: str, state: str) -> dict[str, Any]:
    return {
        "ok": False,
        "status": "blocked",
        "command": command,
        "state": state,
        "error": {
            "category": "invalid_workflow_state",
            "message": f"Cannot run {command} while session is in state `{state}`.",
            "suggested_next_action": "Call one of the next allowed tools.",
            "recoverable": True,
        },
        "suggested_next_tools": next_allowed_tools(state),
    }


def success(
    *,
    command: str,
    session_id: str,
    state: str,
    artifacts: dict[str, str],
    suggested_next_tools: list[str],
) -> dict[str, Any]:
    return {
        "ok": True,
        "status": "success",
        "command": command,
        "session_id": session_id,
        "state": state,
        "artifacts": artifacts,
        "suggested_next_tools": suggested_next_tools,
    }


def failure(
    *,
    command: str,
    category: str,
    message: str,
    suggested_next_action: str,
    suggested_next_tools: list[str],
) -> dict[str, Any]:
    return {
        "ok": False,
        "status": "failed",
        "command": command,
        "error": {
            "category": category,
            "message": message,
            "suggested_next_action": suggested_next_action,
            "recoverable": True,
        },
        "suggested_next_tools": suggested_next_tools,
    }


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def new_session_id() -> str:
    return "session_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
