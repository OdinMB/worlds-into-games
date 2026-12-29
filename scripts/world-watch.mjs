// Keeps the file the page reads of a world (`generated/client.json`) in step with the world's texts.

import { spawn } from "node:child_process";
import { join } from "node:path";

import { NOT_INSTALLED, ROOT, venvProgram } from "./venv.mjs";
import { watchFiles } from "./watch.mjs";

export const WORLDS = join(ROOT, "worlds");

/**
 * Writes the world's file. Resolves to null once it is written, or, where the world can't be played, to
 * what stands in the way; nothing is written then.
 */
export function buildWorld(name) {
  return new Promise((resolve, reject) => {
    const child = spawn(venvProgram("python"), ["-m", "worlds_into_games.world_kit", "build", name], {
      cwd: ROOT,
      env: { ...process.env, WORLDS_DIR: WORLDS, PYTHONUTF8: "1" },
      stdio: ["ignore", "ignore", "pipe"],
      windowsHide: true,
    });
    let said = "";
    child.stderr.setEncoding("utf-8").on("data", (text) => (said += text));
    child.on("error", reject);
    child.on("close", (code) => {
      if (code === 0) resolve(null);
      else resolve(said.includes("No module named") ? NOT_INSTALLED : said.trim());
    });
  });
}

/** Calls `onChange` after each change to the world's texts. */
export function watchWorld(name, onChange) {
  return watchFiles(join(WORLDS, name), isText, onChange);
}

/** Whether a file of a world, by its path there, holds words its author wrote. An editor's own files start
 * with a dot. */
export const isText = (file) => /(^|\/)[^./][^/]*\.(ya?ml|md)$/.test(file) && file !== "prompts.md";
