// `npm run world -- new|check|prompts|build <name>`: the tools for whoever makes a world, which are Python
// (server/src/worlds_into_games/world_kit/) and run in the server's venv, whatever the system.

import { spawnSync } from "node:child_process";

import { ROOT, venvProgram } from "./venv.mjs";

const { status } = spawnSync(venvProgram("python"), ["-m", "worlds_into_games.world_kit", ...process.argv.slice(2)], {
  cwd: ROOT,
  stdio: "inherit",
  // Python on Windows would otherwise write curly quotes and dashes in the terminal's old code page.
  env: { ...process.env, PYTHONUTF8: "1" },
});
process.exitCode = status ?? 1;
