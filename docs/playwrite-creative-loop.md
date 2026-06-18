# Playwrite Creative Loop

Playwrite is the human play bridge. It captures real gameplay inside the running Godot project, replays it, and can promote it into a durable wrapper playtest.

## Concepts

```text
Draft Playwrite:
    Saved input trace from a launched Godot game.

Replay:
    Deterministic replay of the draft through the Godot Sight bridge.

Wrapper Playtest:
    Promoted replay plus evidence checkpoints.

Replay Guard:
    Warning the human not to touch input devices during replay.

Checkpoint Selection:
    Human-approved assertions/screenshots that make replay useful as evidence.
```

## Creative use

Use Playwrite when the question is experiential:

```text
Does the mechanic feel legible?
Does the player discover the verb?
What does the player try first?
What behavior do they repeat voluntarily?
Where do they hesitate?
```

## Workflow

```text
1. Run experiment scene.
2. Start Playwrite capture.
3. Human plays focused session.
4. Stop capture.
5. Replay draft.
6. Promote to wrapper playtest if useful.
7. Ask short post-play questions.
8. Feed trace and notes into MDA analysis and reframe proposal.
```

## Post-play questions

Ask only a small set:

1. What did you think the mechanic was?
2. What did you try first?
3. What felt confusing?
4. What felt worth exploring?
5. Should this direction be killed, iterated, or reframed?

## Privacy rule

No OS-level input capture. No global input hooks. Capture stays inside the running Godot project.
