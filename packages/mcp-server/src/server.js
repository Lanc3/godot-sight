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
  action: "Godot input action name to press.",
  host: "Bridge host name or IP address."
};

const NUMBER_ARGS = {
  duration_ms: "Input duration in milliseconds.",
  port: "Bridge port.",
  timeout_ms: "Timeout in milliseconds."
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

  return shape;
}

function schemaWithRequired(schema, required) {
  return required ? schema : schema.optional();
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const server = createServer();
  await server.connect(new StdioServerTransport());
}
