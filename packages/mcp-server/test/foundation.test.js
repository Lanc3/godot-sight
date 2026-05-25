import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "../../..");

describe("foundation workspace", () => {
  it("contains the required repository skeleton", () => {
    for (const path of [
      "packages/mcp-server",
      "packages/supervisor",
      "packages/godot-addon",
      "packages/schemas",
      "packages/examples",
      "docs/phases",
      "docs/features",
      "docs/testing"
    ]) {
      assert.equal(existsSync(resolve(root, path)), true, `${path} should exist`);
    }
  });

  it("documents the setup and test path", () => {
    const readme = readFileSync(resolve(root, "README.md"), "utf8");
    assert.match(readme, /## Setup/);
    assert.match(readme, /python -m pytest packages\/supervisor\/tests/);
    assert.match(readme, /npm test --workspace packages\/mcp-server/);
  });
});
