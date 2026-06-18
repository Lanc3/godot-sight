import { describe, it } from "node:test";
import assert from "node:assert/strict";

import {
  invokeToolWithRunner,
  listTools,
  PROMPT_DEFINITIONS,
  RESOURCE_DEFINITIONS
} from "../src/tools.js";
import { createServer } from "../src/server.js";

function successfulSupervisor(command) {
  return {
    stdout: JSON.stringify({
      ok: true,
      status: "success",
      command,
      session_id: "session_test",
      state: "briefed",
      artifacts: { brief: "D:\\game\\design\\creative_sessions\\session_test\\brief.json" },
      suggested_next_tools: ["creative_project_dna"]
    })
  };
}

describe("Sight Creative MCP wrappers", () => {
  it("lists required creative tools", () => {
    const names = listTools().map((tool) => tool.name);
    assert.ok(names.includes("creative_session_start"));
    assert.ok(names.includes("creative_brief_create"));
    assert.ok(names.includes("creative_feature_spec_create"));
    assert.ok(names.includes("creative_experiment_compile"));
    assert.ok(names.includes("creative_experiment_run"));
    assert.ok(names.includes("creative_evidence_analyze"));
    assert.ok(names.includes("creative_mda_analyze"));
    assert.ok(names.includes("creative_reframe_suggest"));
    assert.ok(names.includes("creative_decision_record"));
  });

  it("delegates to the Sight Creative supervisor CLI", async () => {
    const calls = [];
    const runner = async (supervisorCommand, commandArgs) => {
      calls.push({ supervisorCommand, commandArgs });
      return successfulSupervisor(commandArgs.join(" "));
    };

    const response = await invokeToolWithRunner(
      "creative_brief_create",
      {
        project: "D:\\game",
        session_id: "session_test",
        brief: "Make dash more interesting.",
        target_aesthetics: ["tension"],
        constraints: ["no new buttons"]
      },
      runner
    );

    assert.deepEqual(calls[0], {
      supervisorCommand: "sight-creative",
      commandArgs: [
        "brief",
        "create",
        "--project",
        "D:\\game",
        "--session-id",
        "session_test",
        "--brief",
        "Make dash more interesting.",
        "--target-aesthetic",
        "tension",
        "--constraint",
        "no new buttons"
      ]
    });
    assert.equal(response.ok, true);
    assert.equal(response.evidence.brief, "D:\\game\\design\\creative_sessions\\session_test\\brief.json");
  });

  it("returns structured failures with suggested next tools", async () => {
    const response = await invokeToolWithRunner("creative_experiment_compile", { project: "D:\\game" }, async () => successfulSupervisor(""));

    assert.equal(response.ok, false);
    assert.equal(response.status, "failed");
    assert.match(response.summary, /Missing required argument/);
  });

  it("exposes required resources and prompts", () => {
    assert.deepEqual(
      RESOURCE_DEFINITIONS.map((resource) => resource.uri),
      [
        "sight://project/dna",
        "sight://session/current",
        "sight://session/{id}/concepts",
        "sight://session/{id}/experiments",
        "sight://schemas/concept-card",
        "sight://schemas/feature-spec",
        "sight://patterns/mechanics",
        "sight://failure-modes/*"
      ]
    );
    assert.deepEqual(
      PROMPT_DEFINITIONS.map((prompt) => prompt.name),
      [
        "sight-create-brief",
        "sight-generate-mechanic-frontier",
        "sight-compile-experiment",
        "sight-review-evidence",
        "sight-reframe-design"
      ]
    );
  });

  it("creates an MCP server", () => {
    assert.ok(createServer());
  });
});
