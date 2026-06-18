import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);

export const TOOL_DEFINITIONS = [
  { name: "godot_sight_doctor", command: ["doctor"], optional: ["timeout_ms"] },
  { name: "godot_sight_project_info", command: ["project-info"], required: ["project"] },
  { name: "godot_sight_verify_project", command: ["verify"], required: ["project"] },
  { name: "godot_sight_run_scene", command: ["run"], required: ["project", "scene"] },
  { name: "godot_sight_stop", command: ["stop"], required: ["project"] },
  { name: "godot_sight_get_logs", command: ["logs"], required: ["project"] },
  { name: "godot_sight_get_runtime_state", command: ["runtime-state"], required: ["project"] },
  { name: "godot_sight_get_scene_tree", command: ["scene-tree"], required: ["project"] },
  { name: "godot_sight_screenshot", command: ["screenshot"], required: ["project"] },
  { name: "godot_sight_input_action", command: ["input"], required: ["project", "action", "duration_ms"] },
  { name: "godot_sight_run_playtest", command: ["playtest"], required: ["project", "file"] },
  {
    name: "godot_sight_get_telemetry",
    command: ["telemetry", "get"],
    required: ["project"],
    optional: ["host", "port", "timeout_ms", "session_id", "experiment_id"]
  },
  {
    name: "godot_sight_clear_telemetry",
    command: ["telemetry", "clear"],
    required: ["project"],
    optional: ["host", "port", "timeout_ms"]
  },
  {
    name: "godot_sight_export_telemetry",
    command: ["telemetry", "export"],
    required: ["project"],
    optional: ["output", "host", "port", "timeout_ms", "session_id", "experiment_id"]
  },
  {
    name: "godot_sight_playwrite_capture_start",
    command: ["playwrite", "capture", "start"],
    required: ["project", "name"],
    optional: ["scene", "host", "port", "timeout_ms"]
  },
  {
    name: "godot_sight_playwrite_capture_stop",
    command: ["playwrite", "capture", "stop"],
    required: ["project", "name"],
    optional: ["host", "port", "timeout_ms"]
  },
  {
    name: "godot_sight_playwrite_replay",
    command: ["playwrite", "replay"],
    required: ["project", "file"],
    optional: ["host", "port", "timeout_ms", "strict_compatibility", "speed_multiplier"]
  },
  {
    name: "godot_sight_playwrite_promote",
    command: ["playwrite", "promote"],
    required: ["project", "file", "verified_run"],
    optional: [
      "output",
      "name",
      "assert_node_exists",
      "assert_node_visible",
      "assert_text_contains",
      "assert_position_changed",
      "screenshots"
    ]
  },
  { name: "godot_sight_latest_report", command: ["report", "latest"], required: ["project"] }
];

export function listTools() {
  return TOOL_DEFINITIONS.map((tool) => ({
    name: tool.name,
    description: `Run ${tool.command.join(" ")} through the Godot Sight supervisor.`
  }));
}

export async function invokeTool(name, args) {
  const supervisorCommand = process.env.GODOT_SIGHT_SUPERVISOR ?? "godot-sight";
  return invokeToolWithRunner(
    name,
    args,
    (command, commandArgs) => execFileAsync(command, commandArgs, { windowsHide: true }),
    supervisorCommand
  );
}

export async function invokeToolWithRunner(name, args, runSupervisor, supervisorCommand = "godot-sight") {
  const definition = TOOL_DEFINITIONS.find((tool) => tool.name === name);
  if (!definition) {
    return failure("unsupported", `Unknown Godot Sight tool: ${name}`, [], {}, ["godot_sight_doctor"]);
  }

  const missing = (definition.required ?? []).filter((key) => args[key] === undefined || args[key] === null);
  if (missing.length > 0) {
    return failure("failed", `Missing required argument(s): ${missing.join(", ")}`, [], {}, []);
  }

  const commandArgs = [...definition.command, ...toSupervisorArgs(args, definition), "--json"];
  try {
    const { stdout } = await runSupervisor(supervisorCommand, commandArgs);
    const supervisor = JSON.parse(stdout);
    return mapSupervisorResponse(name, supervisor);
  } catch (error) {
    const stdout = error?.stdout;
    if (stdout) {
      try {
        return mapSupervisorResponse(name, JSON.parse(stdout));
      } catch {
        // Fall through to process error.
      }
    }
    return failure(
      "failed",
      `Supervisor command failed for ${name}: ${error.message}`,
      [{ category: "process_error", message: error.message }],
      {},
      ["godot_sight_doctor"]
    );
  }
}

function toSupervisorArgs(args, definition) {
  const output = [];
  const requiresProject = (definition.required ?? []).includes("project");
  if (requiresProject) appendScalarArg(output, "--project", args.project);
  appendScalarArg(output, "--scene", args.scene);
  appendScalarArg(output, "--file", args.file);
  appendScalarArg(output, "--verified-run", args.verified_run);
  appendScalarArg(output, "--output", args.output);
  appendScalarArg(output, "--name", args.name);
  appendScalarArg(output, "--action", args.action);
  appendScalarArg(output, "--duration-ms", args.duration_ms);
  appendScalarArg(output, "--session-id", args.session_id);
  appendScalarArg(output, "--experiment-id", args.experiment_id);
  appendScalarArg(output, "--host", args.host);
  appendScalarArg(output, "--port", args.port);
  appendScalarArg(output, "--timeout-ms", args.timeout_ms);
  appendBooleanFlag(output, "--strict-compatibility", args.strict_compatibility);
  appendScalarArg(output, "--speed-multiplier", args.speed_multiplier);
  appendRepeatedArg(output, "--assert-node-exists", args.assert_node_exists);
  appendRepeatedArg(output, "--assert-node-visible", args.assert_node_visible);
  appendTextCheckpointArgs(output, args.assert_text_contains);
  appendRepeatedArg(output, "--assert-position-changed", args.assert_position_changed);
  appendRepeatedArg(output, "--screenshot", args.screenshots);
  return output;
}

function appendScalarArg(output, flag, value) {
  if (value !== undefined && value !== null && value !== "") {
    output.push(flag, String(value));
  }
}

function appendBooleanFlag(output, flag, value) {
  if (value === true) {
    output.push(flag);
  }
}

function appendRepeatedArg(output, flag, values = []) {
  for (const value of values) {
    appendScalarArg(output, flag, value);
  }
}

function appendTextCheckpointArgs(output, checkpoints = []) {
  for (const checkpoint of checkpoints) {
    output.push("--assert-text-contains", checkpoint.path, checkpoint.text);
  }
}

function mapSupervisorResponse(toolName, supervisor) {
  const ok = supervisor.status === "success";
  return {
    ok,
    status: supervisor.status,
    summary: summarize(toolName, supervisor),
    data: supervisor,
    errors: supervisor.errors ?? [],
    evidence: supervisor.evidence ?? {},
    suggested_next_tools: ok ? [] : suggestedTools(toolName, supervisor)
  };
}

function summarize(toolName, supervisor) {
  if (supervisor.status === "success") {
    return `${toolName} completed successfully.`;
  }
  return `${toolName} returned ${supervisor.status}.`;
}

function suggestedTools(toolName, supervisor) {
  if (toolName === "godot_sight_verify_project") {
    return ["godot_sight_latest_report", "godot_sight_get_logs"];
  }
  if (supervisor.status === "not_available") {
    return ["godot_sight_doctor"];
  }
  return ["godot_sight_latest_report"];
}

function failure(status, summary, errors, evidence, suggested_next_tools) {
  return {
    ok: false,
    status,
    summary,
    errors,
    evidence,
    suggested_next_tools,
    data: {}
  };
}
