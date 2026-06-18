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
from .playwrite import (
    run_playwrite_capture_start,
    run_playwrite_capture_stop,
    run_playwrite_promote,
    run_playwrite_replay,
)
from .report import run_report_latest
from .project_info import run_project_info
from .run_stop import read_runtime_state, run_project, stop_project
from .scene_tree import run_scene_tree
from .screenshot import run_screenshot
from .telemetry import run_telemetry_clear, run_telemetry_export, run_telemetry_get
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

    telemetry = subparsers.add_parser("telemetry", help="Read or clear runtime telemetry from the bridge.")
    telemetry_subcommands = telemetry.add_subparsers(dest="telemetry_command", required=True)
    telemetry_get = telemetry_subcommands.add_parser("get", help="Collect the current runtime telemetry trace.")
    telemetry_get.add_argument("--project", required=True, help="Path to a Godot project directory.")
    telemetry_get.add_argument("--host", default="127.0.0.1")
    telemetry_get.add_argument("--port", type=int, default=8765)
    telemetry_get.add_argument("--session-id")
    telemetry_get.add_argument("--experiment-id")
    telemetry_get.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    telemetry_get.add_argument("--timeout-ms", type=int, default=5000)

    telemetry_clear = telemetry_subcommands.add_parser("clear", help="Clear the current runtime telemetry trace.")
    telemetry_clear.add_argument("--project", required=True, help="Path to a Godot project directory.")
    telemetry_clear.add_argument("--host", default="127.0.0.1")
    telemetry_clear.add_argument("--port", type=int, default=8765)
    telemetry_clear.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    telemetry_clear.add_argument("--timeout-ms", type=int, default=5000)

    telemetry_export = telemetry_subcommands.add_parser("export", help="Export the current runtime telemetry trace.")
    telemetry_export.add_argument("--project", required=True, help="Path to a Godot project directory.")
    telemetry_export.add_argument("--output", help="Output JSON path. Defaults under .godot_sight/telemetry/.")
    telemetry_export.add_argument("--host", default="127.0.0.1")
    telemetry_export.add_argument("--port", type=int, default=8765)
    telemetry_export.add_argument("--session-id")
    telemetry_export.add_argument("--experiment-id")
    telemetry_export.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    telemetry_export.add_argument("--timeout-ms", type=int, default=5000)

    playwrite = subparsers.add_parser("playwrite", help="Record or replay Godot Sight playwrites.")
    playwrite_subcommands = playwrite.add_subparsers(dest="playwrite_command", required=True)
    playwrite_replay = playwrite_subcommands.add_parser(
        "replay",
        help="Replay a hand-authored .playwrite.yml against a running bridge.",
    )
    playwrite_replay.add_argument("--project", required=True, help="Path to a Godot project directory.")
    playwrite_replay.add_argument("--file", required=True, help="Path to a .playwrite.yml file.")
    playwrite_replay.add_argument("--host", default="127.0.0.1")
    playwrite_replay.add_argument("--port", type=int, default=8765)
    playwrite_replay.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    playwrite_replay.add_argument("--timeout-ms", type=int, default=10000)
    playwrite_replay.add_argument(
        "--strict-compatibility",
        action="store_true",
        help="Fail before replay when captured/runtime replay environments are incompatible.",
    )
    playwrite_replay.add_argument(
        "--speed-multiplier",
        type=float,
        default=None,
        help="Replay speed multiplier (overrides playwrite file value).",
    )

    playwrite_promote = playwrite_subcommands.add_parser(
        "promote",
        help="Promote a verified Playwrite into a Wrapper Playtest.",
    )
    playwrite_promote.add_argument("--project", required=True, help="Path to a Godot project directory.")
    playwrite_promote.add_argument("--file", required=True, help="Path to a .playwrite.yml file.")
    playwrite_promote.add_argument("--verified-run", required=True, help="Path to a successful replay result.json.")
    playwrite_promote.add_argument("--output", help="Path for the generated wrapper playtest YAML.")
    playwrite_promote.add_argument("--name", help="Generated wrapper playtest name.")
    playwrite_promote.add_argument(
        "--assert-node-exists",
        action="append",
        default=[],
        help="Add an Evidence Checkpoint asserting that a node path exists.",
    )
    playwrite_promote.add_argument(
        "--assert-node-visible",
        action="append",
        default=[],
        help="Add an Evidence Checkpoint asserting that a node path is visible.",
    )
    playwrite_promote.add_argument(
        "--assert-text-contains",
        action="append",
        default=[],
        nargs=2,
        metavar=("PATH", "TEXT"),
        help="Add an Evidence Checkpoint asserting that a node text property contains text.",
    )
    playwrite_promote.add_argument(
        "--assert-position-changed",
        action="append",
        default=[],
        help="Add an Evidence Checkpoint asserting that a node position changes.",
    )
    playwrite_promote.add_argument(
        "--screenshot",
        action="append",
        default=[],
        help="Add an Evidence Checkpoint that captures a screenshot with this name.",
    )
    playwrite_promote.add_argument("--json", action="store_true", help="Emit a structured JSON response.")

    playwrite_capture = playwrite_subcommands.add_parser("capture", help="Capture Draft Playwrites from gameplay.")
    playwrite_capture_subcommands = playwrite_capture.add_subparsers(dest="capture_command", required=True)
    capture_start = playwrite_capture_subcommands.add_parser(
        "start",
        help="Start Playwrite Capture in the running Godot game.",
    )
    capture_start.add_argument("--project", required=True, help="Path to a Godot project directory.")
    capture_start.add_argument("--name", required=True, help="Draft playwrite name (used for the output file).")
    capture_start.add_argument(
        "--scene",
        help="Optional Start Scene metadata (res:// path). Defaults to bridge current scene when omitted.",
    )
    capture_start.add_argument("--host", default="127.0.0.1")
    capture_start.add_argument("--port", type=int, default=8765)
    capture_start.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    capture_start.add_argument("--timeout-ms", type=int, default=10000)

    capture_stop = playwrite_capture_subcommands.add_parser(
        "stop",
        help="Stop capture and write a Draft Playwrite under .godot_sight/playwrites/.",
    )
    capture_stop.add_argument("--project", required=True, help="Path to a Godot project directory.")
    capture_stop.add_argument("--name", required=True, help="Draft playwrite name used when capture started.")
    capture_stop.add_argument("--host", default="127.0.0.1")
    capture_stop.add_argument("--port", type=int, default=8765)
    capture_stop.add_argument("--json", action="store_true", help="Emit a structured JSON response.")
    capture_stop.add_argument("--timeout-ms", type=int, default=10000)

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
    elif args.command == "telemetry" and args.telemetry_command == "get":
        response = run_telemetry_get(
            project_path=args.project,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
            session_id=args.session_id,
            experiment_id=args.experiment_id,
        )
    elif args.command == "telemetry" and args.telemetry_command == "clear":
        response = run_telemetry_clear(
            project_path=args.project,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
        )
    elif args.command == "telemetry" and args.telemetry_command == "export":
        response = run_telemetry_export(
            project_path=args.project,
            output=args.output,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
            session_id=args.session_id,
            experiment_id=args.experiment_id,
        )
    elif args.command == "playwrite" and args.playwrite_command == "replay":
        response = run_playwrite_replay(
            project_path=args.project,
            playwrite_file=args.file,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
            strict_compatibility=args.strict_compatibility,
            speed_multiplier=args.speed_multiplier,
        )
    elif args.command == "playwrite" and args.playwrite_command == "promote":
        response = run_playwrite_promote(
            project_path=args.project,
            playwrite_file=args.file,
            verified_run=args.verified_run,
            output=args.output,
            name=args.name,
            assert_node_exists=args.assert_node_exists,
            assert_node_visible=args.assert_node_visible,
            assert_text_contains=args.assert_text_contains,
            assert_position_changed=args.assert_position_changed,
            screenshots=args.screenshot,
        )
    elif args.command == "playwrite" and args.playwrite_command == "capture" and args.capture_command == "start":
        response = run_playwrite_capture_start(
            project_path=args.project,
            name=args.name,
            scene=args.scene,
            host=args.host,
            port=args.port,
            timeout_ms=args.timeout_ms,
        )
    elif args.command == "playwrite" and args.playwrite_command == "capture" and args.capture_command == "stop":
        response = run_playwrite_capture_stop(
            project_path=args.project,
            name=args.name,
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
