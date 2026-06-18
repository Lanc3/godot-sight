# Creative MCP Server Design

`packages/creative-mcp-server/` is a thin TypeScript MCP adapter over the `sight-creative` supervisor CLI.

## Rules

- Do not implement creative logic in the MCP server.
- Do not duplicate Godot Sight runtime calls in the MCP server.
- Validate required arguments.
- Delegate to `sight-creative` CLI.
- Parse JSON stdout.
- Map supervisor responses to MCP structured content.
- Return artifact paths and suggested next tools.

## Server instruction

The MCP server must expose this instruction at initialization, with the first 512 characters self-contained:

```text
For game-design, UI, mechanic, level, economy, or game-feel work, do not implement the first idea. First create a brief, map assumptions, generate combinational/exploratory/transformational candidates, evaluate novelty/value/coherence/feasibility, compile a minimum Godot experiment, gather Godot Sight evidence, then reframe or record a decision.
```

## Tool response shape

```json
{
  "ok": true,
  "status": "success",
  "summary": "creative_experiment_compile completed successfully.",
  "structuredContent": {},
  "artifacts": {},
  "errors": [],
  "suggested_next_tools": []
}
```

## Implementation pattern

Mirror the existing Godot Sight MCP server pattern:

```text
MCP tool call → CLI args → supervisor JSON → mapped MCP response
```

## Required tests

- lists tools
- missing required args
- invalid JSON from supervisor
- supervisor failed response
- successful response with artifacts
- tool timeout mapping
- structured output schema shape
