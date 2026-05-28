# Examples

Godot fixture projects used by tests and release acceptance gates.

## Playtest Project

`playtest_project` includes Playtest and Playwrite fixtures used by supervisor smoke coverage:

- `playwrites/keyboard_mouse_replay.playwrite.yml` demonstrates a portable keyboard+mouse Raw Playwrite without resolved typed text.
- `playtests/wrapper_playwrite_smoke.yml` demonstrates a Wrapper Playtest that replays the Playwrite and adds Evidence Checkpoints.
- `PLAYWRITES.md` documents the local record, replay, promote, regression, and Replay Reports flow.
