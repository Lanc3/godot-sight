import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);

export const TOOL_DEFINITIONS = [
  { name: "creative_session_start", command: ["session", "start"], required: ["project"], optional: ["session_id"] },
  { name: "creative_session_status", command: ["session", "status"], required: ["project"], optional: ["session_id"] },
  { name: "creative_project_dna", command: ["project-dna"], required: ["project", "session_id"] },
  { name: "creative_brief_create", command: ["brief", "create"], required: ["project", "session_id", "brief"], optional: ["target_aesthetics", "constraints", "non_goals"] },
  { name: "creative_design_space_map", command: ["design-space", "map"], required: ["project", "session_id"] },
  { name: "creative_assumption_mine", command: ["assumption", "mine"], required: ["project", "session_id"] },
  { name: "creative_precedent_search", command: ["precedent", "search"], required: ["project", "session_id"], optional: ["query"] },
  { name: "creative_feature_spec_create", command: ["feature-spec", "create"], required: ["project", "session_id"] },
  { name: "creative_concept_generate", command: ["concept", "generate"], required: ["project", "session_id"] },
  { name: "creative_concept_evaluate", command: ["concept", "evaluate"], required: ["project", "session_id"] },
  { name: "creative_frontier_select", command: ["frontier", "select"], required: ["project", "session_id"] },
  { name: "creative_experiment_compile", command: ["experiment", "compile"], required: ["project", "session_id"], optional: ["experiment_id", "scene"] },
  { name: "creative_experiment_validate", command: ["experiment", "validate"], required: ["project", "session_id"], optional: ["experiment_id"] },
  { name: "creative_experiment_run", command: ["experiment", "run"], required: ["project", "session_id"], optional: ["experiment_id"] },
  { name: "creative_evidence_analyze", command: ["evidence", "analyze"], required: ["project", "session_id"], optional: ["experiment_id"] },
  { name: "creative_mda_analyze", command: ["mda", "analyze"], required: ["project", "session_id"], optional: ["experiment_id"] },
  { name: "creative_reframe_suggest", command: ["reframe", "suggest"], required: ["project", "session_id"], optional: ["experiment_id"] },
  { name: "creative_decision_record", command: ["decision", "record"], required: ["project", "session_id"], optional: ["experiment_id", "decision_id", "status", "accepted_by", "reasoning", "next_steps"] }
];

export const RESOURCE_DEFINITIONS = [
  { name: "project_dna", uri: "sight://project/dna", description: "Current project DNA artifact." },
  { name: "session_current", uri: "sight://session/current", description: "Current creative session manifest." },
  { name: "session_concepts", uri: "sight://session/{id}/concepts", description: "Concept candidates for a session." },
  { name: "session_experiments", uri: "sight://session/{id}/experiments", description: "Compiled experiments for a session." },
  { name: "schema_concept_card", uri: "sight://schemas/concept-card", description: "ConceptCard schema." },
  { name: "schema_feature_spec", uri: "sight://schemas/feature-spec", description: "FeatureSpec schema." },
  { name: "patterns_mechanics", uri: "sight://patterns/mechanics", description: "Mechanic pattern cards." },
  { name: "failure_modes", uri: "sight://failure-modes/*", description: "Failure-mode card collection." }
];

export const PROMPT_DEFINITIONS = [
  { name: "sight-create-brief", text: "Create a Sight Creative brief before proposing implementation." },
  { name: "sight-generate-mechanic-frontier", text: "Create a card-grounded FeatureSpec, then generate combinational, exploratory, and transformational mechanics and select a quality-diversity frontier." },
  { name: "sight-compile-experiment", text: "Compile the selected concept into a Godot experiment, Codex handoff, telemetry plan, and playtest skeleton." },
  { name: "sight-review-evidence", text: "Review Godot Sight evidence and separate functional facts from dynamics and aesthetic proxies." },
  { name: "sight-reframe-design", text: "Suggest a design reframe when evidence contradicts the original frame." }
];

export function listTools() {
  return TOOL_DEFINITIONS.map((tool) => ({
    name: tool.name,
    description: `Run ${tool.command.join(" ")} through the Sight Creative supervisor.`
  }));
}

export async function invokeTool(name, args) {
  const supervisorCommand = process.env.SIGHT_CREATIVE_SUPERVISOR ?? "sight-creative";
  return invokeToolWithRunner(
    name,
    args,
    (command, commandArgs) => execFileAsync(command, commandArgs, { windowsHide: true }),
    supervisorCommand
  );
}

export async function invokeToolWithRunner(name, args, runSupervisor, supervisorCommand = "sight-creative") {
  const definition = TOOL_DEFINITIONS.find((tool) => tool.name === name);
  if (!definition) {
    return failure("unsupported", `Unknown Sight Creative tool: ${name}`, ["creative_session_status"]);
  }

  const missing = (definition.required ?? []).filter((key) => args[key] === undefined || args[key] === null);
  if (missing.length > 0) {
    return failure("failed", `Missing required argument(s): ${missing.join(", ")}`, []);
  }

  const commandArgs = [...definition.command, ...toSupervisorArgs(args, definition)];
  try {
    const { stdout } = await runSupervisor(supervisorCommand, commandArgs);
    return mapSupervisorResponse(name, JSON.parse(stdout));
  } catch (error) {
    const stdout = error?.stdout;
    if (stdout) {
      try {
        return mapSupervisorResponse(name, JSON.parse(stdout));
      } catch {
        // Fall through to process error.
      }
    }
    return failure("failed", `Creative supervisor command failed for ${name}: ${error.message}`, ["creative_session_status"]);
  }
}

function toSupervisorArgs(args, definition) {
  const output = [];
  appendScalarArg(output, "--project", args.project);
  appendScalarArg(output, "--session-id", args.session_id);
  appendScalarArg(output, "--brief", args.brief);
  appendScalarArg(output, "--query", args.query);
  appendScalarArg(output, "--experiment-id", args.experiment_id);
  appendScalarArg(output, "--scene", args.scene);
  appendScalarArg(output, "--decision-id", args.decision_id);
  appendScalarArg(output, "--status", args.status);
  appendScalarArg(output, "--accepted-by", args.accepted_by);
  appendRepeatedArg(output, "--target-aesthetic", args.target_aesthetics);
  appendRepeatedArg(output, "--constraint", args.constraints);
  appendRepeatedArg(output, "--non-goal", args.non_goals);
  appendRepeatedArg(output, "--reasoning", args.reasoning);
  appendRepeatedArg(output, "--next-step", args.next_steps);
  return output.filter((value) => value !== undefined && value !== null);
}

function appendScalarArg(output, flag, value) {
  if (value !== undefined && value !== null && value !== "") {
    output.push(flag, String(value));
  }
}

function appendRepeatedArg(output, flag, values = []) {
  for (const value of values ?? []) {
    appendScalarArg(output, flag, value);
  }
}

function mapSupervisorResponse(toolName, supervisor) {
  return {
    ok: supervisor.ok === true,
    status: supervisor.status,
    summary: supervisor.ok ? `${toolName} completed successfully.` : `${toolName} returned ${supervisor.status}.`,
    data: supervisor,
    errors: supervisor.error ? [supervisor.error] : [],
    evidence: supervisor.artifacts ?? {},
    suggested_next_tools: supervisor.suggested_next_tools ?? []
  };
}

function failure(status, summary, suggested_next_tools) {
  return {
    ok: false,
    status,
    summary,
    errors: [],
    evidence: {},
    suggested_next_tools,
    data: {}
  };
}
