import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { resolve } from "node:path";

import { invokeTool, listTools } from "../src/tools.js";

const root = resolve(import.meta.dirname, "../../..");
const brokenProject = resolve(root, "packages/examples/broken_script_project");

describe("MCP tool wrappers", () => {
  it("lists required Godot Sight tools", () => {
    const names = listTools().map((tool) => tool.name);

    assert.ok(names.includes("godot_sight_doctor"));
    assert.ok(names.includes("godot_sight_verify_project"));
  });

  it("invokes doctor through the supervisor", async () => {
    const response = await invokeTool("godot_sight_doctor", {});

    assert.equal(typeof response.ok, "boolean");
    assert.equal(response.data.command, "doctor");
    assert.ok(["success", "not_available"].includes(response.status));
  });

  it("ignores project when invoking doctor", async () => {
    const response = await invokeTool("godot_sight_doctor", {
      project: "C:\\example\\some-godot-project"
    });

    assert.equal(response.data.command, "doctor");
    assert.doesNotMatch(response.summary ?? "", /unrecognized arguments/i);
  });

  it("maps verify failures to the MCP failure shape", async () => {
    const response = await invokeTool("godot_sight_verify_project", { project: brokenProject });

    assert.equal(response.ok, false);
    assert.equal(response.status, "failed");
    assert.match(response.summary, /verify/i);
    assert.ok(Array.isArray(response.errors));
    assert.ok(response.evidence.report_file);
    assert.ok(Array.isArray(response.suggested_next_tools));
  });
});
