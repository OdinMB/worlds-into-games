import assert from "node:assert/strict";
import { test } from "node:test";

import { readArgs } from "./dev-args.mjs";

const WORLDS = ["heist", "salt_caravan"];
const read = (args, env = {}) => readArgs(args, env, WORLDS);

test("who tells the stories and the world stand in either order", () => {
  const both = { mode: "rehearsal", world: "heist" };
  assert.deepEqual(read(["rehearsal", "heist"]), both);
  assert.deepEqual(read(["heist", "rehearsal"]), both);
});

test("what is not named is left open", () => {
  assert.deepEqual(read([]), { mode: undefined, world: undefined });
  assert.deepEqual(read(["haiku"]), { mode: "haiku", world: undefined });
  assert.deepEqual(read(["heist"]), { mode: undefined, world: "heist" });
});

test("the shell's SETTING is the world where none is named, and an empty one is none", () => {
  assert.equal(read(["rehearsal"], { SETTING: "heist" }).world, "heist");
  assert.equal(read(["salt_caravan"], { SETTING: "heist" }).world, "salt_caravan");
  assert.equal(read([], { SETTING: "" }).world, undefined);
});

test("a word that is neither is refused, naming the worlds there are", () => {
  assert.throws(() => read(["rehearsal", "hiest"]), /hiest[^]*heist, salt_caravan/);
  assert.throws(() => read([], { SETTING: "hiest" }), /SETTING[^]*hiest[^]*heist, salt_caravan/);
});

test("two worlds, or two ways of telling, are refused", () => {
  assert.throws(() => read(["heist", "salt_caravan"]), /heist.*salt_caravan/);
  assert.throws(() => read(["live", "haiku"]), /live.*haiku/);
});
