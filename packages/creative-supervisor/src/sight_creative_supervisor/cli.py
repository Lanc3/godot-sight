from __future__ import annotations

import argparse
import json
from typing import Sequence

from .operations import handle_command


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sight-creative")
    subparsers = parser.add_subparsers(dest="group", required=True)

    session = subparsers.add_parser("session")
    session_sub = session.add_subparsers(dest="action", required=True)
    session_start = session_sub.add_parser("start")
    add_project(session_start)
    session_start.add_argument("--session-id")
    session_sub.add_parser("status").add_argument("--project", required=True)
    session_sub.choices["status"].add_argument("--session-id")

    project_dna = subparsers.add_parser("project-dna")
    add_session_args(project_dna)

    brief = subparsers.add_parser("brief")
    brief_sub = brief.add_subparsers(dest="action", required=True)
    brief_create = brief_sub.add_parser("create")
    add_session_args(brief_create)
    brief_create.add_argument("--brief", required=True)
    brief_create.add_argument("--target-aesthetic", dest="target_aesthetics", action="append", default=[])
    brief_create.add_argument("--constraint", dest="constraints", action="append", default=[])
    brief_create.add_argument("--non-goal", dest="non_goals", action="append", default=[])

    design_space = subparsers.add_parser("design-space")
    design_space_sub = design_space.add_subparsers(dest="action", required=True)
    add_session_args(design_space_sub.add_parser("map"))

    assumption = subparsers.add_parser("assumption")
    assumption_sub = assumption.add_subparsers(dest="action", required=True)
    add_session_args(assumption_sub.add_parser("mine"))

    precedent = subparsers.add_parser("precedent")
    precedent_sub = precedent.add_subparsers(dest="action", required=True)
    precedent_search = precedent_sub.add_parser("search")
    add_session_args(precedent_search)
    precedent_search.add_argument("--query")

    feature_spec = subparsers.add_parser("feature-spec")
    feature_spec_sub = feature_spec.add_subparsers(dest="action", required=True)
    add_session_args(feature_spec_sub.add_parser("create"))

    concept = subparsers.add_parser("concept")
    concept_sub = concept.add_subparsers(dest="action", required=True)
    add_session_args(concept_sub.add_parser("generate"))
    add_session_args(concept_sub.add_parser("evaluate"))

    frontier = subparsers.add_parser("frontier")
    frontier_sub = frontier.add_subparsers(dest="action", required=True)
    add_session_args(frontier_sub.add_parser("select"))

    experiment = subparsers.add_parser("experiment")
    experiment_sub = experiment.add_subparsers(dest="action", required=True)
    compile_parser = experiment_sub.add_parser("compile")
    add_session_args(compile_parser)
    compile_parser.add_argument("--experiment-id")
    compile_parser.add_argument("--scene")
    validate_parser = experiment_sub.add_parser("validate")
    add_session_args(validate_parser)
    validate_parser.add_argument("--experiment-id")
    run_parser = experiment_sub.add_parser("run")
    add_session_args(run_parser)
    run_parser.add_argument("--experiment-id")

    evidence = subparsers.add_parser("evidence")
    evidence_sub = evidence.add_subparsers(dest="action", required=True)
    evidence_analyze = evidence_sub.add_parser("analyze")
    add_session_args(evidence_analyze)
    evidence_analyze.add_argument("--experiment-id")

    mda = subparsers.add_parser("mda")
    mda_sub = mda.add_subparsers(dest="action", required=True)
    mda_analyze = mda_sub.add_parser("analyze")
    add_session_args(mda_analyze)
    mda_analyze.add_argument("--experiment-id")

    reframe = subparsers.add_parser("reframe")
    reframe_sub = reframe.add_subparsers(dest="action", required=True)
    reframe_suggest = reframe_sub.add_parser("suggest")
    add_session_args(reframe_suggest)
    reframe_suggest.add_argument("--experiment-id")

    decision = subparsers.add_parser("decision")
    decision_sub = decision.add_subparsers(dest="action", required=True)
    decision_record = decision_sub.add_parser("record")
    add_session_args(decision_record)
    decision_record.add_argument("--experiment-id")
    decision_record.add_argument("--decision-id")
    decision_record.add_argument("--status", choices=["accepted", "rejected", "iterate", "reframe"], default="iterate")
    decision_record.add_argument("--accepted-by", choices=["human", "agent_with_policy"])
    decision_record.add_argument("--reasoning", action="append", default=[])
    decision_record.add_argument("--next-step", dest="next_steps", action="append", default=[])

    return parser


def add_project(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project", required=True)


def add_session_args(parser: argparse.ArgumentParser) -> None:
    add_project(parser)
    parser.add_argument("--session-id", required=True)


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    payload = vars(args)
    command = command_name(args)
    clean_payload = {key: value for key, value in payload.items() if key not in {"group", "action"}}
    try:
        response = handle_command(command, **clean_payload)
    except FileNotFoundError as exc:
        response = {
            "ok": False,
            "status": "failed",
            "command": command,
            "error": {
                "category": "session_not_found",
                "message": str(exc),
                "suggested_next_action": "Run `sight-creative session start` or pass a valid session id.",
                "recoverable": True,
            },
            "suggested_next_tools": ["creative_session_start"],
        }
    print(json.dumps(response, indent=2, sort_keys=True))
    return 0 if response.get("ok") else 1


def command_name(args: argparse.Namespace) -> str:
    group = args.group
    action = getattr(args, "action", None)
    if group == "session" and action == "start":
        return "creative_session_start"
    if group == "session" and action == "status":
        return "creative_session_status"
    if group == "project-dna":
        return "creative_project_dna"
    if group == "brief" and action == "create":
        return "creative_brief_create"
    if group == "design-space" and action == "map":
        return "creative_design_space_map"
    if group == "assumption" and action == "mine":
        return "creative_assumption_mine"
    if group == "precedent" and action == "search":
        return "creative_precedent_search"
    if group == "feature-spec" and action == "create":
        return "creative_feature_spec_create"
    if group == "concept" and action == "generate":
        return "creative_concept_generate"
    if group == "concept" and action == "evaluate":
        return "creative_concept_evaluate"
    if group == "frontier" and action == "select":
        return "creative_frontier_select"
    if group == "experiment" and action == "compile":
        return "creative_experiment_compile"
    if group == "experiment" and action == "validate":
        return "creative_experiment_validate"
    if group == "experiment" and action == "run":
        return "creative_experiment_run"
    if group == "evidence" and action == "analyze":
        return "creative_evidence_analyze"
    if group == "mda" and action == "analyze":
        return "creative_mda_analyze"
    if group == "reframe" and action == "suggest":
        return "creative_reframe_suggest"
    if group == "decision" and action == "record":
        return "creative_decision_record"
    raise AssertionError(f"Unhandled command: {group} {action}")


def console_main() -> int:
    return main()


if __name__ == "__main__":
    raise SystemExit(console_main())
