import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "../../..");
const playwriteExampleFiles = [
  "packages/examples/playtest_project/playwrites/keyboard_mouse_replay.playwrite.yml",
  "packages/examples/playtest_project/playtests/wrapper_playwrite_smoke.yml",
  "packages/examples/playtest_project/PLAYWRITES.md"
];

function trackedFilesUnder(path) {
  const output = execFileSync("git", ["ls-files", path], { cwd: root, encoding: "utf8" });
  return output.split(/\r?\n/).filter(Boolean);
}

describe("foundation workspace", () => {
  it("contains the required repository skeleton", () => {
    for (const path of [
      "packages/mcp-server",
      "packages/supervisor",
      "packages/godot-addon",
      "packages/schemas",
      "packages/examples",
      "docs/phases",
      "docs/features",
      "docs/testing"
    ]) {
      assert.equal(existsSync(resolve(root, path)), true, `${path} should exist`);
    }
  });

  it("documents the setup and test path", () => {
    const readme = readFileSync(resolve(root, "README.md"), "utf8");
    assert.match(readme, /## Setup/);
    assert.match(readme, /python -m pytest packages\/supervisor\/tests/);
    assert.match(readme, /npm test --workspace packages\/mcp-server/);
  });

  it("ships the user-invocable player-writer skill", () => {
    const skillPath = resolve(root, "cursor-skills/skills/player-writer/SKILL.md");

    assert.equal(existsSync(skillPath), true, "player-writer skill should exist");
    const skill = readFileSync(skillPath, "utf8");
    assert.match(skill, /^name: player-writer$/m);
    assert.match(skill, /^user-invocable: true$/m);
    assert.match(skill, /\/player-writer/);
  });

  it("documents player-writer domain vocabulary and safety boundaries", () => {
    const skill = readFileSync(resolve(root, "cursor-skills/skills/player-writer/SKILL.md"), "utf8");

    for (const term of [
      "Playwrite",
      "Draft Playwrite",
      "Wrapper Playtest",
      "Evidence Checkpoint",
      "Checkpoint Selection",
      "Replay Guard",
      "Structured Confirmation"
    ]) {
      assert.match(skill, new RegExp(term), `player-writer skill should use ${term}`);
    }

    assert.doesNotMatch(skill, /\brecording\b/i);
    assert.match(skill, /not (?:use|perform|capture through) OS-level input capture/i);
    assert.match(skill, /not (?:use|perform|capture through) global input capture/i);
    assert.match(skill, /not (?:a|an|use|perform) keylogger/i);
  });

  it("requires structured confirmations for replay, promotion, and checkpoint selection", () => {
    const skill = readFileSync(resolve(root, "cursor-skills/skills/player-writer/SKILL.md"), "utf8");

    assert.match(skill, /AskQuestion/);
    assert.match(skill, /before replay/i);
    assert.match(skill, /before promotion/i);
    assert.match(skill, /during Checkpoint Selection/i);
    assert.match(skill, /replay_confirm/);
    assert.match(skill, /promotion_confirm/);
    assert.match(skill, /checkpoint_selection/);
  });

  it("maps player-writer phases to Godot Sight MCP tools", () => {
    const skill = readFileSync(resolve(root, "cursor-skills/skills/player-writer/SKILL.md"), "utf8");

    for (const tool of [
      "godot_sight_project_info",
      "godot_sight_run_scene",
      "godot_sight_playwrite_capture_start",
      "godot_sight_playwrite_capture_stop",
      "godot_sight_playwrite_replay",
      "godot_sight_playwrite_promote",
      "godot_sight_stop"
    ]) {
      assert.match(skill, new RegExp(tool), `player-writer skill should mention ${tool}`);
    }

    assert.match(skill, /Start Scene/i);
    assert.match(skill, /target an already-running game/i);
  });

  it("keeps playwrites draft-only until promotion and warns before replay", () => {
    const skill = readFileSync(resolve(root, "cursor-skills/skills/player-writer/SKILL.md"), "utf8");

    assert.match(skill, /raw Playwrites? as drafts until promotion/i);
    assert.match(skill, /not durable regression evidence until replay and promotion/i);
    assert.match(skill, /Before replay[\s\S]*do not touch input devices/i);
    assert.match(skill, /Replay Contamination/i);
  });

  it("documents a full manual player-writer smoke flow", () => {
    const smokePath = resolve(root, "cursor-skills/skills/player-writer/smoke.md");

    assert.equal(existsSync(smokePath), true, "player-writer smoke doc should exist");
    const smoke = readFileSync(smokePath, "utf8");
    for (const phrase of [
      "/player-writer",
      "choose a Playwrite name",
      "choose a Start Scene",
      "start capture",
      "stop capture",
      "Draft Playwrite",
      "Replay Guard",
      "Checkpoint Selection",
      "promote",
      "Wrapper Playtest"
    ]) {
      assert.match(smoke, new RegExp(phrase, "i"), `smoke doc should mention ${phrase}`);
    }
  });

  it("documents player-writer installation and verification in cursor skills README", () => {
    const readme = readFileSync(resolve(root, "cursor-skills/README.md"), "utf8");

    assert.match(readme, /player-writer/);
    assert.match(readme, /cp -r cursor-skills\/skills\/player-writer/);
    assert.match(readme, /Copy-Item -Recurse cursor-skills\\skills\\player-writer/);
    assert.match(readme, /\/player-writer/);
    assert.match(readme, /smoke\.md/);
  });

  it("documents the Playwrite example flow from capture to regression evidence", () => {
    const guidePath = resolve(root, "packages/examples/playtest_project/PLAYWRITES.md");

    assert.equal(existsSync(guidePath), true, "playtest project Playwrite guide should exist");
    const guide = readFileSync(guidePath, "utf8");

    assert.match(guide, /Raw Playwrite/i);
    assert.match(guide, /Wrapper Playtest/i);
    assert.match(guide, /regression evidence/i);
    assert.match(guide, /godot-sight playwrite capture start/);
    assert.match(guide, /godot-sight playwrite capture stop/);
    assert.match(guide, /godot-sight playwrite replay/);
    assert.match(guide, /godot-sight playwrite promote/);
    assert.match(guide, /godot-sight playtest/);
    assert.match(guide, /Replay Reports/i);
  });

  it("keeps Playwrite examples portable and inside Godot capture boundaries", () => {
    for (const path of playwriteExampleFiles) {
      const content = readFileSync(resolve(root, path), "utf8");

      assert.doesNotMatch(content, /(?:^|[^A-Za-z])[A-Za-z]:[\\/]/, `${path} should not contain Windows absolute paths`);
      assert.doesNotMatch(content, /(?:^|[\s"'`])(?:~\/|\/Users\/|\/home\/|C:\\Users\\)/, `${path} should not contain home paths`);
      assert.doesNotMatch(content, /^\s*text:/m, `${path} should not store resolved typed text`);
      assert.doesNotMatch(content, /keylogger/i, `${path} should avoid unsafe capture wording`);
      assert.doesNotMatch(content, /global desktop/i, `${path} should avoid desktop capture wording`);
    }

    const guide = readFileSync(resolve(root, "packages/examples/playtest_project/PLAYWRITES.md"), "utf8");
    assert.match(guide, /capture stays inside the running Godot project/i);
    assert.deepEqual(trackedFilesUnder("packages/examples/playtest_project/.godot_sight/runs"), []);
  });

  it("indexes the Playwrite and Wrapper Playtest fixtures in example docs", () => {
    const examplesReadme = readFileSync(resolve(root, "packages/examples/README.md"), "utf8");
    const fixtures = readFileSync(resolve(root, "docs/testing/fixtures.md"), "utf8");

    for (const doc of [examplesReadme, fixtures]) {
      assert.match(doc, /keyboard_mouse_replay\.playwrite\.yml/);
      assert.match(doc, /wrapper_playwrite_smoke\.yml/);
      assert.match(doc, /PLAYWRITES\.md/);
    }
  });
});
