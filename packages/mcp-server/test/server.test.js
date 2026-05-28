import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { resolve } from "node:path";

import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const root = resolve(import.meta.dirname, "../../..");

describe("MCP stdio server", () => {
  it("lists and invokes Godot Sight tools over stdio", async () => {
    const client = new Client({ name: "godot-sight-test", version: "0.0.0" });
    const transport = new StdioClientTransport({
      command: "node",
      args: [resolve(root, "packages/mcp-server/src/server.js")],
      cwd: root,
      stderr: "pipe",
      env: {
        ...process.env,
        GODOT_SIGHT_SUPERVISOR: process.env.GODOT_SIGHT_SUPERVISOR ?? "godot-sight"
      }
    });

    await client.connect(transport);
    try {
      const tools = await client.listTools();
      assert.ok(tools.tools.some((tool) => tool.name === "godot_sight_doctor"));
      assert.ok(tools.tools.some((tool) => tool.name === "godot_sight_playwrite_replay"));
      assert.ok(tools.tools.some((tool) => tool.name === "godot_sight_playwrite_promote"));

      const replayTool = tools.tools.find((tool) => tool.name === "godot_sight_playwrite_replay");
      assert.ok(replayTool.inputSchema.properties.strict_compatibility);
      assert.ok(replayTool.inputSchema.properties.speed_multiplier);

      const promoteTool = tools.tools.find((tool) => tool.name === "godot_sight_playwrite_promote");
      assert.ok(promoteTool.inputSchema.properties.verified_run);
      assert.equal(promoteTool.inputSchema.properties.assert_node_exists.type, "array");
      assert.equal(promoteTool.inputSchema.properties.assert_text_contains.type, "array");
      assert.equal(promoteTool.inputSchema.properties.assert_text_contains.items.type, "object");

      const response = await client.callTool({ name: "godot_sight_doctor", arguments: {} });
      assert.equal(response.content[0].type, "text");

      const parsed = JSON.parse(response.content[0].text);
      assert.equal(typeof parsed.ok, "boolean");
      assert.equal(parsed.data.command, "doctor");
    } finally {
      await client.close();
    }
  });
});
