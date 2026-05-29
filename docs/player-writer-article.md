# Player Writer: Turning Human Playtesting Into Repeatable Godot Automation

Playtesting is one of the most valuable parts of game development, but it is also one of the easiest to lose.

A player finds a bug. A designer discovers that a flow feels wrong. A developer clicks through a sequence that exposes a broken menu, a bad transition, or a gameplay edge case. Then everyone tries to describe what happened: where they clicked, what scene they were in, how long they waited, what changed on screen.

That works once. It does not scale.

The new Player Writer flow in Godot Sight is built to capture those moments while they are happening and turn them into reusable automation.

## The Problem

Most game testing still depends on fragile human memory.

When a bug happens during play, the exact sequence matters. A missed click, a short delay, a different mouse position, or a scene transition can be the difference between reproducing the issue and losing it completely.

Traditional automated tests help, but they often do not match how people actually play. They are usually written after the fact, by hand, and they tend to focus on clean technical paths rather than messy real player behavior.

Player Writer closes that gap.

## What Player Writer Does

Player Writer lets a human play the game normally while Godot Sight records the input stream as a Playwrite.

That Playwrite can then be replayed through the Godot Sight supervisor. Once approved, it can be promoted into a Wrapper Playtest with assertions and evidence capture.

In practical terms, this means a human play session can become a repeatable regression test.

The flow now includes:

- An in-game overlay that confirms capture is ready and shows captured inputs live.
- Mouse-position replay that preserves recorded click locations across scenes.
- Replay contamination detection so unexpected human input is separated from automation.
- Shutdown recovery, so closing the game can gracefully finish capture instead of losing the session.
- Automatic cleanup, so managed replay runs close the game after completion.
- Cursor skill guidance for a smoother agent-led Player Writer workflow.

## Why This Saves Time

The time savings come from removing the manual translation step.

Instead of asking a tester or developer to explain the exact reproduction path, Player Writer records it. Instead of rebuilding that path by hand in a test script, the captured Playwrite becomes the source material for replay and promotion.

That shortens the path from "I found something" to "we can test this forever."

It also makes playtesting more useful for AI agents. The agent does not need to guess what the player did. It can inspect the captured artifact, replay it, collect evidence, and help turn the behavior into a durable test.

## A Step Toward Autonomous Game Development

This update is not just about faster regression testing. It is a step toward a larger goal: giving agents the feedback loops they need to build games more independently.

For an agent to build a game well, it needs more than source code access. It needs to run the game, observe behavior, compare outcomes, and learn from real interaction.

Player Writer gives the agent a bridge between human gameplay and automated verification.

A designer can play through the intended experience. The system can record it. The agent can replay it, verify it, and eventually use that loop to protect features while continuing to build.

That is how we move from agents that only edit code to agents that can participate in the full game development cycle.

## What Comes Next

With Player Writer merged, Godot Sight is closer to a workflow where human play, automated replay, and agent-driven development all reinforce each other.

The immediate win is less time lost recreating playtest sessions.

The bigger win is a foundation for game-building agents that can see, test, and improve the games they are working on.
