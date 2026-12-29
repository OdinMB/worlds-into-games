import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, test } from "node:test";
import { setTimeout as wait } from "node:timers/promises";

import { watchFiles } from "./watch.mjs";

let folder;
let watcher;

beforeEach(() => {
  folder = mkdtempSync(join(tmpdir(), "watched-"));
  mkdirSync(join(folder, "inner"));
  save("a.yaml", "a");
});

afterEach(() => {
  watcher.close();
  rmSync(folder, { recursive: true, force: true });
});

const save = (file, text) => writeFileSync(join(folder, file), text);
const isYaml = (file) => file.endsWith(".yaml");

/** Waits until `holds`, or fails after a few seconds. */
async function until(holds) {
  for (let left = 100; !holds(); left -= 1) {
    assert.ok(left > 0, "it never happened");
    await wait(50);
  }
}

test("a file that is changed, added or deleted is noticed, wherever it lies", async () => {
  let calls = 0;
  watcher = watchFiles(folder, isYaml, async () => void (calls += 1));
  save("a.yaml", "ab");
  await until(() => calls === 1);
  save("inner/b.yaml", "new");
  await until(() => calls === 2);
  rmSync(join(folder, "inner", "b.yaml"));
  await until(() => calls === 3);
});

test("a file that an editor replaces is noticed each time", async () => {
  let calls = 0;
  watcher = watchFiles(folder, isYaml, async () => void (calls += 1));
  for (const time of [1, 2, 3]) {
    save("a.yaml.new", "a".repeat(time + 1));
    renameSync(join(folder, "a.yaml.new"), join(folder, "a.yaml"));
    await until(() => calls === time);
  }
});

test("a folder that is gone is a change, and so is its return", async () => {
  let calls = 0;
  watcher = watchFiles(folder, isYaml, async () => void (calls += 1));
  rmSync(folder, { recursive: true });
  await until(() => calls === 1);
  mkdirSync(folder);
  save("a.yaml", "a");
  await until(() => calls === 2);
});

test("a file that doesn't count is not noticed", async () => {
  let calls = 0;
  watcher = watchFiles(folder, isYaml, async () => void (calls += 1));
  save("inner/written-by-a-tool.json", "{}");
  await wait(1500);
  assert.equal(calls, 0);
});

test("a file saved during a call is taken on after it, never beside it", async () => {
  let running = 0;
  let most = 0;
  let calls = 0;
  watcher = watchFiles(folder, isYaml, async () => {
    running += 1;
    most = Math.max(most, running);
    if (calls === 0) save("a.yaml", "saved meanwhile");
    await wait(500);
    running -= 1;
    calls += 1;
  });
  save("a.yaml", "ab");
  await until(() => calls === 2);
  await wait(1500);
  assert.equal(calls, 2);
  assert.equal(most, 1);
});
