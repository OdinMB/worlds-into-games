import assert from "node:assert/strict";
import { test } from "node:test";

import { isText } from "./world-watch.mjs";

test("a world's texts are what its author wrote, not what the tools or an editor did", () => {
  const files = ["crew.yaml", "world.md", "challenges/door.yaml", "crew.yml"];
  const others = ["prompts.md", "generated/client.json", "pictures/icon.png", ".#crew.yaml", "challenges/.door.yaml", "challenges"];
  assert.deepEqual([...files, ...others].filter(isText), files);
});
