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
  { name: "godot_sight_latest_report", command: ["report", "latest"], required: ["project"] }
];

export function listTools() {
  return TOOL_DEFINITIONS.map((tool) => ({
    name: tool.name,
    description: `Run ${tool.command.join(" ")} through the Godot Sight supervisor.`
  }));
}

export async function invokeTool(name, args) {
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
    const supervisorCommand = process.env.GODOT_SIGHT_SUPERVISOR ?? "godot-sight";
    const { stdout } = await execFileAsync(supervisorCommand, commandArgs, { windowsHide: true });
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
  if (args.project && requiresProject) output.push("--project", args.project);
  if (args.scene) output.push("--scene", args.scene);
  if (args.file) output.push("--file", args.file);
  if (args.action) output.push("--action", args.action);
  if (args.duration_ms !== undefined) output.push("--duration-ms", String(args.duration_ms));
  if (args.host) output.push("--host", args.host);
  if (args.port !== undefined) output.push("--port", String(args.port));
  if (args.timeout_ms !== undefined) output.push("--timeout-ms", String(args.timeout_ms));
  return output;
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
