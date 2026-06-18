import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { resolve } from "node:path";

import { invokeTool, invokeToolWithRunner, listTools } from "../src/tools.js";

const root = resolve(import.meta.dirname, "../../..");
const brokenProject = resolve(root, "packages/examples/broken_script_project");

function successfulSupervisor(command) {
  return {
    stdout: JSON.stringify({
      status: "success",
      command,
      data: {},
      errors: [],
      warnings: [],
      evidence: {}
    })
  };
}

describe("MCP tool wrappers", () => {
  it("lists required Godot Sight tools", () => {
    const names = listTools().map((tool) => tool.name);

    assert.ok(names.includes("godot_sight_doctor"));
    assert.ok(names.includes("godot_sight_verify_project"));
    assert.ok(names.includes("godot_sight_playwrite_capture_start"));
    assert.ok(names.includes("godot_sight_playwrite_capture_stop"));
    assert.ok(names.includes("godot_sight_playwrite_replay"));
    assert.ok(names.includes("godot_sight_playwrite_promote"));
    assert.ok(names.includes("godot_sight_get_telemetry"));
    assert.ok(names.includes("godot_sight_clear_telemetry"));
    assert.ok(names.includes("godot_sight_export_telemetry"));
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

  it("returns a structured failure when playwrite replay is missing required arguments", async () => {
    const response = await invokeTool("godot_sight_playwrite_replay", {
      project: "C:\\example\\some-godot-project"
    });

    assert.equal(response.ok, false);
    assert.equal(response.status, "failed");
    assert.match(response.summary, /Missing required argument\(s\): file/);
    assert.deepEqual(response.errors, []);
    assert.deepEqual(response.evidence, {});
    assert.deepEqual(response.data, {});
  });

  it("maps playwrite capture start and stop arguments to supervisor commands", async () => {
    const calls = [];
    const runner = async (supervisorCommand, commandArgs) => {
      calls.push({ supervisorCommand, commandArgs });
      return successfulSupervisor(commandArgs.join(" "));
    };

    await invokeToolWithRunner(
      "godot_sight_playwrite_capture_start",
      {
        project: "D:\\game",
        name: "menu_flow",
        scene: "res://main.tscn",
        host: "127.0.0.1",
        port: 8765,
        timeout_ms: 5000
      },
      runner
    );
    await invokeToolWithRunner(
      "godot_sight_playwrite_capture_stop",
      {
        project: "D:\\game",
        name: "menu_flow",
        port: 8765
      },
      runner
    );

    assert.deepEqual(calls[0].commandArgs, [
      "playwrite",
      "capture",
      "start",
      "--project",
      "D:\\game",
      "--scene",
      "res://main.tscn",
      "--name",
      "menu_flow",
      "--host",
      "127.0.0.1",
      "--port",
      "8765",
      "--timeout-ms",
      "5000",
      "--json"
    ]);
    assert.deepEqual(calls[1].commandArgs, [
      "playwrite",
      "capture",
      "stop",
      "--project",
      "D:\\game",
      "--name",
      "menu_flow",
      "--port",
      "8765",
      "--json"
    ]);
  });

  it("maps playwrite replay arguments and preserves supervisor evidence", async () => {
    const calls = [];
    const runner = async (supervisorCommand, commandArgs) => {
      calls.push({ supervisorCommand, commandArgs });
      return {
        stdout: JSON.stringify({
          status: "success",
          command: "playwrite-replay",
          data: { playwrite_result: { status: "success", playwrite: "menu_flow" } },
          errors: [],
          warnings: [],
          evidence: {
            run_dir: "D:\\game\\.godot_sight\\runs\\run-1",
            report_file: "D:\\game\\.godot_sight\\runs\\run-1\\report.md",
            result_file: "D:\\game\\.godot_sight\\runs\\run-1\\result.json"
          }
        })
      };
    };

    const response = await invokeToolWithRunner(
      "godot_sight_playwrite_replay",
      {
        project: "D:\\game",
        file: "D:\\game\\playwrites\\menu_flow.playwrite.yml",
        host: "127.0.0.1",
        port: 8765,
        timeout_ms: 5000,
        strict_compatibility: true,
        speed_multiplier: 2.5
      },
      runner
    );

    assert.deepEqual(calls[0].commandArgs, [
      "playwrite",
      "replay",
      "--project",
      "D:\\game",
      "--file",
      "D:\\game\\playwrites\\menu_flow.playwrite.yml",
      "--host",
      "127.0.0.1",
      "--port",
      "8765",
      "--timeout-ms",
      "5000",
      "--strict-compatibility",
      "--speed-multiplier",
      "2.5",
      "--json"
    ]);
    assert.equal(response.ok, true);
    assert.equal(response.data.command, "playwrite-replay");
    assert.equal(response.evidence.result_file, "D:\\game\\.godot_sight\\runs\\run-1\\result.json");
  });

  it("maps playwrite promotion checkpoint arguments to supervisor flags", async () => {
    const calls = [];
    const runner = async (supervisorCommand, commandArgs) => {
      calls.push({ supervisorCommand, commandArgs });
      return {
        stdout: JSON.stringify({
          status: "success",
          command: "playwrite-promote",
          data: {
            playwrite_promotion_result: {
              status: "success",
              wrapper_path: "D:\\game\\playtests\\menu_flow_wrapper.yml",
              checkpoints: 5
            }
          },
          errors: [],
          warnings: [],
          evidence: { wrapper_file: "D:\\game\\playtests\\menu_flow_wrapper.yml" }
        })
      };
    };

    const response = await invokeToolWithRunner(
      "godot_sight_playwrite_promote",
      {
        project: "D:\\game",
        file: "D:\\game\\playwrites\\menu_flow.playwrite.yml",
        verified_run: "D:\\game\\.godot_sight\\runs\\run-1\\result.json",
        output: "D:\\game\\playtests\\menu_flow_wrapper.yml",
        name: "menu_flow_wrapper",
        assert_node_exists: ["/root/Main"],
        assert_node_visible: ["/root/Main/HUD"],
        assert_text_contains: [{ path: "/root/Main/HUD/Label", text: "Start" }],
        assert_position_changed: ["/root/Main/Player"],
        screenshots: ["after_replay"]
      },
      runner
    );

    assert.deepEqual(calls[0].commandArgs, [
      "playwrite",
      "promote",
      "--project",
      "D:\\game",
      "--file",
      "D:\\game\\playwrites\\menu_flow.playwrite.yml",
      "--verified-run",
      "D:\\game\\.godot_sight\\runs\\run-1\\result.json",
      "--output",
      "D:\\game\\playtests\\menu_flow_wrapper.yml",
      "--name",
      "menu_flow_wrapper",
      "--assert-node-exists",
      "/root/Main",
      "--assert-node-visible",
      "/root/Main/HUD",
      "--assert-text-contains",
      "/root/Main/HUD/Label",
      "Start",
      "--assert-position-changed",
      "/root/Main/Player",
      "--screenshot",
      "after_replay",
      "--json"
    ]);
    assert.equal(response.ok, true);
    assert.equal(response.evidence.wrapper_file, "D:\\game\\playtests\\menu_flow_wrapper.yml");
  });

  it("maps telemetry arguments to supervisor commands", async () => {
    const calls = [];
    const runner = async (supervisorCommand, commandArgs) => {
      calls.push({ supervisorCommand, commandArgs });
      return successfulSupervisor(commandArgs.join(" "));
    };

    await invokeToolWithRunner(
      "godot_sight_get_telemetry",
      {
        project: "D:\\game",
        host: "127.0.0.1",
        port: 8765,
        timeout_ms: 5000,
        session_id: "session_1",
        experiment_id: "exp_1"
      },
      runner
    );
    await invokeToolWithRunner(
      "godot_sight_clear_telemetry",
      {
        project: "D:\\game",
        port: 8765
      },
      runner
    );
    await invokeToolWithRunner(
      "godot_sight_export_telemetry",
      {
        project: "D:\\game",
        output: "D:\\game\\trace.json",
        experiment_id: "exp_1"
      },
      runner
    );

    assert.deepEqual(calls[0].commandArgs, [
      "telemetry",
      "get",
      "--project",
      "D:\\game",
      "--session-id",
      "session_1",
      "--experiment-id",
      "exp_1",
      "--host",
      "127.0.0.1",
      "--port",
      "8765",
      "--timeout-ms",
      "5000",
      "--json"
    ]);
    assert.deepEqual(calls[1].commandArgs, [
      "telemetry",
      "clear",
      "--project",
      "D:\\game",
      "--port",
      "8765",
      "--json"
    ]);
    assert.deepEqual(calls[2].commandArgs, [
      "telemetry",
      "export",
      "--project",
      "D:\\game",
      "--output",
      "D:\\game\\trace.json",
      "--experiment-id",
      "exp_1",
      "--json"
    ]);
  });

  it("maps playwrite supervisor failures to the MCP failure shape", async () => {
    const response = await invokeToolWithRunner(
      "godot_sight_playwrite_replay",
      {
        project: "D:\\game",
        file: "D:\\game\\playwrites\\menu_flow.playwrite.yml"
      },
      async () => ({
        stdout: JSON.stringify({
          status: "failed",
          command: "playwrite-replay",
          data: { playwrite_result: { status: "failed", playwrite: "menu_flow" } },
          errors: [{ category: "runtime_error", message: "Replay failed." }],
          evidence: {
            report_file: "D:\\game\\.godot_sight\\runs\\run-1\\report.md",
            result_file: "D:\\game\\.godot_sight\\runs\\run-1\\result.json"
          }
        })
      })
    );

    assert.equal(response.ok, false);
    assert.equal(response.status, "failed");
    assert.match(response.summary, /playwrite_replay/i);
    assert.equal(response.errors[0].message, "Replay failed.");
    assert.equal(response.evidence.report_file, "D:\\game\\.godot_sight\\runs\\run-1\\report.md");
    assert.ok(response.suggested_next_tools.includes("godot_sight_latest_report"));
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
