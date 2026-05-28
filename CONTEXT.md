# Godot Sight

Godot Sight is a local runtime evidence system for AI-assisted Godot development. This language defines the product concepts used when discussing recorded human gameplay, deterministic replay, and regression evidence.

## Language

**Playwrite**:
A saved human-recorded input trace that can be replayed against a Godot scene. A **playwrite** may later be promoted into a **playtest**, but by itself it is a recording, not an assertion-rich regression test.
_Avoid_: recording, recorded playtest, player-writer file

**Playwrite File**:
The human-readable `.playwrite.yml` artifact that stores a **playwrite**. Its filename marks it as a replay trace rather than a normal playtest.
_Avoid_: `.yml` playtest file, binary recording

**Playwrite Schema**:
The versioned structure of a **playwrite file**. Every playwrite declares its schema version so replay can reject, migrate, or explain incompatible files.
_Avoid_: implicit format, package-version-only format

**Draft Playwrite**:
A newly captured **playwrite** that has not yet been accepted as durable project evidence. Draft playwrites are disposable until the user verifies replay and chooses to promote them.
_Avoid_: regression test, committed playtest

**Playtest**:
A deterministic gameplay check that combines replayable actions with assertions or evidence. A **playtest** is suitable for regression testing in a way a raw **playwrite** is not.
_Avoid_: raw recording, bare input trace

**Playwrite Promotion**:
The decision to turn a validated **playwrite** into a **playtest** or other regression artifact. Promotion happens after replay verification and should add meaningful assertions or evidence.
_Avoid_: auto-save as test, automatic regression

**Wrapper Playtest**:
A **playtest** that replays an approved **playwrite** and adds assertions or evidence checkpoints. A wrapper playtest makes a recorded path suitable for regression testing without hiding the underlying trace.
_Avoid_: inline event dump, raw playwrite as test

**Evidence Checkpoint**:
An observable outcome attached to a replay, such as an assertion or screenshot, that helps prove the game reached the intended state. Evidence checkpoints are what make promoted playtests useful for regression testing.
_Avoid_: raw input, successful replay only

**Checkpoint Selection**:
The promotion step where useful **evidence checkpoints** are chosen for a **wrapper playtest**. The agent may propose checkpoints, but the user decides which ones become durable regression evidence.
_Avoid_: automatic assertion generation, manual-only test writing

**Replay Event**:
One recorded user input moment within a **playwrite**, including its timing relative to nearby events. Replay events preserve enough detail to repeat the user's gameplay path.
_Avoid_: test step, assertion

**Supported Input Set**:
The input event types a **playwrite** can capture and replay. The first supported set covers keyboard events, mouse buttons, mouse wheel, and meaningful pointer movement.
_Avoid_: all input devices, unsupported controller capture

**Text Capture**:
Optional capture of resolved text content typed during a **capture session**. Text capture is separate from keyboard event capture and should be explicitly enabled.
_Avoid_: implicit text logging, password capture

**Replay Timing**:
The preserved timing between **replay events**. Replay timing is faithful by default, though a replay may intentionally use a speed multiplier when exact human pacing is unnecessary.
_Avoid_: fixed delay, compressed wait

**Replay Compatibility**:
The degree to which a **playwrite replay** matches the original capture environment, especially start scene and viewport size. Mismatches should be visible to the user, and strict runs may reject them.
_Avoid_: silent mismatch, best-effort-only replay

**Replay Contamination**:
Unexpected real user input received during **playwrite replay**. Contamination does not require OS-level blocking, but it should be reported because it can invalidate replay evidence.
_Avoid_: silent interference, blocked desktop input

**Replay Environment**:
The captured context needed to judge whether **playwrite replay** is comparable to the original capture, such as start scene, viewport size, project identity, and engine version. It is evidence for compatibility, not a full game-state snapshot.
_Avoid_: save state, deterministic world snapshot

**Focus Gap**:
A period during **playwrite capture** when the launched game is no longer focused. Input capture pauses during a focus gap and the resulting playwrite should warn that replay may be less reliable.
_Avoid_: desktop capture, hidden pause

**Semantic Annotation**:
Optional meaning attached to a **replay event**, such as the matching game action or target control. Semantic annotations help convert a **playwrite** into a maintainable **playtest**.
_Avoid_: primary input, required assertion

**Pointer Path**:
The meaningful mouse movement preserved in a **playwrite**, especially clicks and drags. Incidental movement may be simplified so the playwrite remains readable and replayable.
_Avoid_: full cursor log, every mouse move

**Playwrite Capture**:
The act of turning a user's focused gameplay session into a **playwrite**. It covers the launched Godot game session only, not global desktop input.
_Avoid_: keylogging, global input capture, desktop recording

**Player Writer**:
The guided agent workflow that helps a user create a **playwrite**, verify replay, and optionally promote it into a **wrapper playtest**. The Player Writer is a workflow role, not the saved artifact.
_Avoid_: playwrite file, raw recorder

**Playwrite Replay**:
The act of driving a running Godot game from a saved **playwrite**. Replay lets the user or agent verify that the recorded path can be repeated before promotion.
_Avoid_: test run, verification by inspection only

**Replay Guard**:
The user-facing confirmation before interactive **playwrite replay** that reminds the user not to touch input devices during replay. Automated replay may bypass the guard only through an explicit automation mode.
_Avoid_: silent replay, hidden input takeover

**Structured Confirmation**:
A bounded user choice presented by the agent before important Player Writer actions, such as replay, promotion, or checkpoint selection. Structured confirmations reduce ambiguity in the guided workflow.
_Avoid_: implicit approval, open-ended confirmation

**Automation Boundary**:
The safety limit around Godot Sight automation. Playwrite features stay inside localhost bridge methods, avoid arbitrary code execution, and require user consent before interactive input replay.
_Avoid_: remote control, arbitrary command execution, unrestricted file writes

**Replay Report**:
The structured evidence produced by **playwrite replay**, especially when replay fails. A replay report follows the same evidence style as other Godot Sight runtime checks.
_Avoid_: console-only failure, hidden replay error

**Capture Session**:
The bounded period during which user gameplay is being captured into a **draft playwrite**. A capture session ends when the launched game exits or when recording is explicitly stopped.
_Avoid_: background recording, always-on capture

**Start Scene**:
The Godot scene used to begin a **capture session** or replay. The default start scene is the project's configured main scene, but targeted flows may choose a specific scene.
_Avoid_: hardcoded menu scene, current editor scene

## Example Dialogue

Developer: "I recorded the menu flow as a playwrite."

Maintainer: "Good. Replay the playwrite once, then add assertions before promoting it to a playtest."
