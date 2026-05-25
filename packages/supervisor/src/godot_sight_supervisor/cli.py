from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Sequence

from .addon import install_addon
from .bridge import run_bridge_ping
from .doctor import run_doctor
from .logs import run_logs
from .input import run_input
from .playtest import run_playtest
from .report import run_report_latest
from .project_info import run_project_info
from .run_stop import read_runtime_state, run_project, stop_project
from .scene_tree import run_scene_tree
from .screenshot import run_screenshot
from .verify import run_verify


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="godot-sight")
    subparsers = parser.add_subparsers(dest="command", required=True)

    doctor = subparsers.add_parser("doctor", help="Diagnose local Godot Sight dependencies.")
    doctor.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    doctor.add_argument("--timeout-ms", type=int, default=5000)

    project_info = subparsers.add_parser("project-info", help="Inspect Godot project metadata.")
    project_info.add_argument("--project", required=True, help="Path to a Godot project directory.")
    project_info.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    project_info.add_argument("--timeout-ms", type=int, default=5000)

    verify = subparsers.add_parser("verify", help="Verify a Godot project.")
    verify.add_argument("--project", required=True, help="Path to a Godot project directory.")
    verify.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    verify.add_argument("--timeout-ms", type=int, default=5000)

    run = subparsers.add_parser("run", help="Launch a Godot project scene.")
    run.add_argument("--project", required=True, help="Path to a Godot project directory.")
    run.add_argument("--scene", required=True, help="Scene to launch, for example res://main.tscn.")
    run.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    run.add_argument("--timeout-ms", type=int, default=5000)

    stop = subparsers.add_parser("stop", help="Stop a managed Godot project process.")
    stop.add_argument("--project", required=True, help="Path to a Godot project directory.")
    stop.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    stop.add_argument("--timeout-ms", type=int, default=5000)

    runtime_state = subparsers.add_parser(
        "runtime-state",
        help="Inspect the current managed Godot process (alive / stale / none).",
    )
    runtime_state.add_argument("--project", required=True, help="Path to a Godot project directory.")
    runtime_state.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    runtime_state.add_argument("--timeout-ms", type=int, default=5000)

    logs = subparsers.add_parser("logs", help="Read and classify recent Godot logs.")
    logs.add_argument("--project", required=True, help="Path to a Godot project directory.")
    logs.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    logs.add_argument("--timeout-ms", type=int, default=5000)
    logs.add_argument("--tail", type=int, default=200, help="Number of recent log lines to return.")

    bridge_ping = subparsers.add_parser("bridge-ping", help="Connect to a localhost Godot Sight bridge.")
    bridge_ping.add_argument("--host", default="127.0.0.1")
    bridge_ping.add_argument("--port", type=int, default=8765)
    bridge_ping.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    bridge_ping.add_argument("--timeout-ms", type=int, default=5000)

    scene_tree = subparsers.add_parser("scene-tree", help="Read the live scene tree from the runtime bridge.")
    scene_tree.add_argument("--project", required=True, help="Path to a Godot project directory.")
    scene_tree.add_argument("--host", default="127.0.0.1")
    scene_tree.add_argument("--port", type=int, default=8765)
    scene_tree.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    scene_tree.add_argument("--timeout-ms", type=int, default=5000)

    screenshot = subparsers.add_parser("screenshot", help="Capture a screenshot through the runtime bridge.")
    screenshot.add_argument("--project", required=True, help="Path to a Godot project directory.")
    screenshot.add_argument("--host", default="127.0.0.1")
    screenshot.add_argument("--port", type=int, default=8765)
    screenshot.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    screenshot.add_argument("--timeout-ms", type=int, default=5000)

    input_command = subparsers.add_parser("input", help="Send an input action through the runtime bridge.")
    input_command.add_argument("--project", required=True, help="Path to a Godot project directory.")
    input_command.add_argument("--action", required=True, help="Godot input action name.")
    input_command.add_argument("--duration-ms", type=int, required=True)
    input_command.add_argument("--host", default="127.0.0.1")
    input_command.add_argument("--port", type=int, default=8765)
    input_command.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    input_command.add_argument("--timeout-ms", type=int, default=5000)

    playtest = subparsers.add_parser("playtest", help="Run a deterministic Godot Sight playtest.")
    playtest.add_argument("--project", required=True, help="Path to a Godot project directory.")
    playtest.add_argument("--file", required=True, help="Path to a playtest YAML file.")
    playtest.add_argument("--host", default="127.0.0.1")
    playtest.add_argument("--port", type=int, default=8765)
    playtest.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    playtest.add_argument("--timeout-ms", type=int, default=10000)

    report = subparsers.add_parser("report", help="Read generated Godot Sight reports.")
    report_subcommands = report.add_subparsers(dest="report_command", required=True)
    latest = report_subcommands.add_parser("latest", help="Read the latest report for a project.")
    latest.add_argument("--project", required=True, help="Path to a Godot project directory.")
    latest.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    latest.add_argument("--timeout-ms", type=int, default=5000)

    install = subparsers.add_parser("install-addon", help="Install the Godot Sight bridge addon into a Godot project.")
    install.add_argument("--project", required=True, help="Path to a Godot project directory.")
    install.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    install.add_argument("--timeout-ms", type=int, default=5000)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    started = time.perf_counter()
    args = build_parser().parse_args(argv)

    if args.command == "doctor":
        response = run_doctor(timeout_ms=args.timeout_ms)
    elif args.command == "project-info":
        response = run_project_info(project_path=args.project)
    elif args.command == "verify":
        response = run_verify(project_path=args.project, timeout_ms=args.timeout_ms)
    elif args.command == "run":
        response = run_project(project_path=args.project, scene=args.scene, timeout_ms=args.timeout_ms)
    elif args.command == "stop":
        response = stop_project(project_path=args.project, timeout_ms=args.timeout_ms)
    elif args.command == "runtime-state":
        response = read_runtime_state(project_path=args.project)
    elif args.command == "logs":
        response = run_logs(project_path=args.project, tail=args.tail)
    elif args.command == "bridge-ping":
        response = run_bridge_ping(host=args.host, port=args.port, timeout_ms=args.timeout_ms)
    elif args.command == "scene-tree":
        response = run_scene_tree(
            project_path=args.project,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
        )
    elif args.command == "screenshot":
        response = run_screenshot(
            project_path=args.project,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
        )
    elif args.command == "input":
        response = run_input(
            project_path=args.project,
            action=args.action,
            duration_ms=args.duration_ms,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
        )
    elif args.command == "playtest":
        response = run_playtest(
            project_path=args.project,
            playtest_file=args.file,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
        )
    elif args.command == "report" and args.report_command == "latest":
        response = run_report_latest(project_path=args.project)
    elif args.command == "install-addon":
        response = install_addon(project_path=args.project)
    else:
        raise AssertionError(f"Unhandled command: {args.command}")

    response["duration_ms"] = max(0, int((time.perf_counter() - started) * 1000))
    print(json.dumps(response, sort_keys=True))
    return 0


def console_main() -> None:
    raise SystemExit(main(sys.argv[1:]))


if __name__ == "__main__":
    console_main()
