# Playwrite Examples

This fixture project demonstrates the Player Writer flow with two committed examples:

- `playwrites/keyboard_mouse_replay.playwrite.yml` is a Raw Playwrite. It is a replay trace only and is not regression evidence by itself.
- `playtests/wrapper_playwrite_smoke.yml` is a Wrapper Playtest. It replays the Raw Playwrite and adds Evidence Checkpoints so the run can serve as regression evidence.

Playwrite capture stays inside the running Godot project through the Godot Sight bridge. The examples avoid machine-specific paths and do not store resolved typed text.

## Local Flow

Start capture while the fixture project is running:

```bash
godot-sight playwrite capture start --project packages/examples/playtest_project --name keyboard_mouse_replay
```

Stop capture and write the Draft Playwrite:

```bash
godot-sight playwrite capture stop --project packages/examples/playtest_project --name keyboard_mouse_replay --output packages/examples/playtest_project/playwrites/keyboard_mouse_replay.playwrite.yml
```

Replay the Raw Playwrite before promotion:

```bash
godot-sight playwrite replay --project packages/examples/playtest_project --file packages/examples/playtest_project/playwrites/keyboard_mouse_replay.playwrite.yml --json
```

Promote a successful replay result into a Wrapper Playtest with Evidence Checkpoints:

```bash
godot-sight playwrite promote --project packages/examples/playtest_project --file packages/examples/playtest_project/playwrites/keyboard_mouse_replay.playwrite.yml --verified-run packages/examples/playtest_project/.godot_sight/runs/<run-id>/result.json --output packages/examples/playtest_project/playtests/wrapper_playwrite_smoke.yml --assert-node-exists /root/Main --screenshot after_playwrite_replay
```

Run the promoted regression fixture:

```bash
godot-sight playtest --project packages/examples/playtest_project --file packages/examples/playtest_project/playtests/wrapper_playwrite_smoke.yml --json
```

## Replay Reports

Each replay and wrapper playtest writes a run directory under the local `.godot_sight/runs/` folder with `report.md`, `result.json`, and `logs.txt`. Replay Reports should be reviewed before promotion because they include compatibility warnings, replay contamination status, and links to generated evidence.
