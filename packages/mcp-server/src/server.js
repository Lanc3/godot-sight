#!/usr/bin/env node
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { fileURLToPath } from "node:url";
import { z } from "zod";

import { invokeTool, TOOL_DEFINITIONS } from "./tools.js";

const STRING_ARGS = {
  project: "Absolute path to the Godot project directory.",
  scene: "Godot scene resource path, for example res://scenes/main/MainMenu.tscn.",
  file: "Absolute path to a playtest file.",
  verified_run: "Absolute path to a successful Playwrite replay result.json file.",
  output: "Output path for a generated artifact.",
  name: "Name for a Playwrite capture or generated wrapper playtest.",
  action: "Godot input action name to press.",
  session_id: "Sight Creative session id to stamp onto telemetry evidence.",
  experiment_id: "Sight Creative experiment id to stamp onto telemetry evidence.",
  host: "Bridge host name or IP address."
};

const NUMBER_ARGS = {
  duration_ms: "Input duration in milliseconds.",
  port: "Bridge port.",
  timeout_ms: "Timeout in milliseconds."
};

const FLOAT_ARGS = {
  speed_multiplier: "Replay speed multiplier."
};

const BOOLEAN_ARGS = {
  strict_compatibility: "Fail replay before injection when replay compatibility checks do not pass."
};

const STRING_ARRAY_ARGS = {
  assert_node_exists: "Node paths that must exist after Playwrite replay.",
  assert_node_visible: "Node paths that must be visible after Playwrite replay.",
  assert_position_changed: "Node paths whose positions must change after Playwrite replay.",
  screenshots: "Screenshot checkpoint names to capture after Playwrite replay."
};

export function createServer() {
  const server = new McpServer({
    name: "godot-sight",
    version: "0.0.0"
  });

  for (const tool of TOOL_DEFINITIONS) {
    server.registerTool(
      tool.name,
      {
        title: tool.name,
        description: `Run \`${tool.command.join(" ")}\` through the Godot Sight supervisor.`,
        inputSchema: inputSchemaFor(tool)
      },
      async (args) => {
        const result = await invokeTool(tool.name, args ?? {});
        return {
          content: [{ type: "text", text: JSON.stringify(result, null, 2) }],
          isError: result.ok === false,
          structuredContent: result
        };
      }
    );
  }

  return server;
}

function inputSchemaFor(tool) {
  const required = new Set(tool.required ?? []);
  const allowed =
    tool.optional === undefined
      ? null
      : new Set([...required, ...tool.optional]);
  const shape = {};

  for (const [name, description] of Object.entries(STRING_ARGS)) {
    if (allowed && !allowed.has(name)) continue;
    shape[name] = schemaWithRequired(z.string().min(1).describe(description), required.has(name));
  }

  for (const [name, description] of Object.entries(NUMBER_ARGS)) {
    if (allowed && !allowed.has(name)) continue;
    shape[name] = schemaWithRequired(z.coerce.number().int().positive().describe(description), required.has(name));
  }

  for (const [name, description] of Object.entries(FLOAT_ARGS)) {
    if (allowed && !allowed.has(name)) continue;
    shape[name] = schemaWithRequired(z.coerce.number().positive().describe(description), required.has(name));
  }

  for (const [name, description] of Object.entries(BOOLEAN_ARGS)) {
    if (allowed && !allowed.has(name)) continue;
    shape[name] = schemaWithRequired(z.boolean().describe(description), required.has(name));
  }

  for (const [name, description] of Object.entries(STRING_ARRAY_ARGS)) {
    if (allowed && !allowed.has(name)) continue;
    shape[name] = schemaWithRequired(z.array(z.string().min(1)).describe(description), required.has(name));
  }

  if (!allowed || allowed.has("assert_text_contains")) {
    shape.assert_text_contains = schemaWithRequired(
      z.array(
        z.object({
          path: z.string().min(1).describe("Node path whose text property must contain the expected text."),
          text: z.string().describe("Expected text substring.")
        })
      ).describe("Text Evidence Checkpoints to assert after Playwrite replay."),
      required.has("assert_text_contains")
    );
  }

  return shape;
}

function schemaWithRequired(schema, required) {
  return required ? schema : schema.optional();
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const server = createServer();
  await server.connect(new StdioServerTransport());
}
