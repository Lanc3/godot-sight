# Player Writer Manual Smoke

Use this smoke test after installing the `player-writer` skill into a Cursor project with the Godot Sight MCP server connected.

1. Invoke `/player-writer`.
2. Choose a Playwrite name such as `menu_flow`.
3. Choose a Start Scene, or accept the project default Start Scene from `godot_sight_project_info`.
4. Let the skill run or target the game, then start capture with `godot_sight_playwrite_capture_start`.
5. Confirm the in-game overlay shows `bridge online - waiting for capture` while launching, then `capture ready - capturing input` once capture starts.
6. Play the path in the focused Godot window and watch the overlay list your recent inputs with a running total.
7. Stop capture by closing the launched game window, or by replying `done`. The agent should stay active, detect the closed managed process with `godot_sight_get_runtime_state`, call `godot_sight_playwrite_capture_stop`, and recover the shutdown draft without reporting failure.
8. Confirm that the result is presented as a Draft Playwrite, not a regression Playtest.
9. The agent should immediately use `AskQuestion` to ask whether to replay now, skip replay, or stop the workflow.
10. Accept the Replay Guard. The agent must warn: do not touch input devices during replay.
11. Replay the Draft Playwrite with `godot_sight_playwrite_replay` and inspect the replay evidence paths.
12. If replay succeeds, use Checkpoint Selection to choose at least one Evidence Checkpoint, such as a node assertion or screenshot.
13. Confirm promotion and run `godot_sight_playwrite_promote`.
14. Verify the output is a Wrapper Playtest that references the Playwrite instead of inlining the raw event trace.

The smoke passes when capture, replay, Checkpoint Selection, and promote all use Structured Confirmation prompts and the final artifact is a Wrapper Playtest.
