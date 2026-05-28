# Fixtures

Use fixtures to keep tests deterministic.

## Required Fixtures

```text
examples/
  minimal_project/
    project.godot
    main.tscn
    scripts/
      main.gd

  broken_script_project/
    project.godot
    main.tscn
    scripts/
      broken.gd

  ui_project/
    project.godot
    main.tscn
    scripts/
      ui_test.gd

  input_project/
    project.godot
    main.tscn
    scripts/
      player.gd

  playtest_project/
    project.godot
    main.tscn
    PLAYWRITES.md
    playwrites/
      minimal_replay.playwrite.yml
      keyboard_mouse_replay.playwrite.yml
    playtests/
      smoke.yml
      failing_inventory.yml
      wrapper_playwrite_smoke.yml
```

## Fixture Rules

- Keep scenes small.
- Avoid external assets.
- Use deterministic positions and labels.
- Use Godot input actions instead of hardware-specific key codes.
- Include one intentionally broken project for verification tests.
- Keep Playwrite fixtures portable and free of resolved typed text.
- Use Wrapper Playtests such as `wrapper_playwrite_smoke.yml` when replay traces need Evidence Checkpoints for regression evidence.
