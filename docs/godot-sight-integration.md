# Godot Sight Integration

Sight Creative must build on the existing Godot Sight runtime evidence system instead of duplicating it.

## Existing Godot Sight tools

Current Godot Sight MCP tools:

```text
godot_sight_doctor
godot_sight_project_info
godot_sight_verify_project
godot_sight_run_scene
godot_sight_stop
godot_sight_get_logs
godot_sight_get_runtime_state
godot_sight_get_scene_tree
godot_sight_screenshot
godot_sight_input_action
godot_sight_run_playtest
godot_sight_get_telemetry
godot_sight_clear_telemetry
godot_sight_export_telemetry
godot_sight_playwrite_capture_start
godot_sight_playwrite_capture_stop
godot_sight_playwrite_replay
godot_sight_playwrite_promote
godot_sight_latest_report
```

## Existing CLI commands

```text
godot-sight doctor --json
godot-sight project-info --project <path> --json
godot-sight verify --project <path> --json
godot-sight run --project <path> --scene res://main.tscn --json
godot-sight stop --project <path> --json
godot-sight runtime-state --project <path> --json
godot-sight logs --project <path> --json
godot-sight scene-tree --project <path> --json
godot-sight screenshot --project <path> --json
godot-sight input --project <path> --action ui_accept --duration-ms 100 --json
godot-sight playtest --project <path> --file <playtest>.yml --json
godot-sight telemetry clear --project <path> --json
godot-sight telemetry get --project <path> --session-id <session> --experiment-id <experiment> --json
godot-sight telemetry export --project <path> --output trace.json --json
godot-sight playwrite capture start --project <path> --name <name> --json
godot-sight playwrite capture stop --project <path> --name <name> --json
godot-sight playwrite replay --project <path> --file <file>.playwrite.yml --json
godot-sight playwrite promote --project <path> --file <file>.playwrite.yml --verified-run <result.json> --json
godot-sight report latest --project <path> --json
```

## Creative experiment run sequence

`creative_experiment_run` should call Godot Sight in this order:

```text
1. verify project
2. run experiment scene
3. get scene tree
4. screenshot opening state
5. run playtest if present
6. get telemetry trace
7. get logs
8. get latest report
9. stop scene
10. write SightEvidenceBundle
```

## Association rule

Every Sight run used by a creative experiment must be associated with:

```text
session_id
experiment_id
concept_id
godot_sight_run_id
report_path
result_json_path
logs_path
screenshots[]
telemetry_trace_path
```

## Do not duplicate

Sight Creative must not reimplement:

- Godot process management
- bridge protocol
- screenshot capture
- scene tree walking
- input injection
- Playwrite recording/replay

Use the existing supervisor/CLI.
