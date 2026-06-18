#!/usr/bin/env node
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { fileURLToPath } from "node:url";
import { z } from "zod";

import { invokeTool, PROMPT_DEFINITIONS, RESOURCE_DEFINITIONS, TOOL_DEFINITIONS } from "./tools.js";

export function createServer() {
  const server = new McpServer({
    name: "sight-creative",
    version: "0.1.0"
  });

  for (const tool of TOOL_DEFINITIONS) {
    server.registerTool(
      tool.name,
      {
        title: tool.name,
        description: `Run \`${tool.command.join(" ")}\` through the Sight Creative supervisor.`,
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

  for (const resource of RESOURCE_DEFINITIONS) {
    server.registerResource(
      resource.name,
      resource.uri,
      { title: resource.name, description: resource.description, mimeType: "text/plain" },
      async (uri) => ({
        contents: [{ uri: uri.href ?? resource.uri, mimeType: "text/plain", text: resource.description }]
      })
    );
  }

  for (const prompt of PROMPT_DEFINITIONS) {
    server.registerPrompt(
      prompt.name,
      { title: prompt.name, description: prompt.text },
      async () => ({
        messages: [{ role: "user", content: { type: "text", text: prompt.text } }]
      })
    );
  }

  return server;
}

function inputSchemaFor(tool) {
  const required = new Set(tool.required ?? []);
  const allowed = new Set([...required, ...(tool.optional ?? [])]);
  const shape = {};
  for (const name of allowed) {
    if (["target_aesthetics", "constraints", "non_goals", "reasoning", "next_steps"].includes(name)) {
      shape[name] = schemaWithRequired(z.array(z.string().min(1)), required.has(name));
    } else {
      shape[name] = schemaWithRequired(z.string().min(1), required.has(name));
    }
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
