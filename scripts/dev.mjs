// `npm run dev`: the game server and the client's dev server together, for playing locally.
// The server reads server/.env through uvicorn's --env-file when the file exists; a variable
// already set in the shell wins over the file. An optional argument names who tells encounters:
//   npm run dev               the live arbiter, the default (ADR-0025)
//   npm run dev -- haiku      Claude Haiku through the Claude Code CLI, no OpenAI spend
//   npm run dev -- rehearsal  free placeholder episodes
// Ctrl+C stops both; if either one stops, the other is stopped too.

import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const windows = process.platform === "win32";
const MODES = ["live", "haiku", "rehearsal"];

const mode = process.argv[2];
if (mode !== undefined && !MODES.includes(mode)) {
  console.error(`Unknown arbiter "${mode}": use one of ${MODES.join(", ")}.`);
  process.exit(2);
}

const uvicorn = join(root, "server", "venv", windows ? "Scripts" : "bin", windows ? "uvicorn.exe" : "uvicorn");
if (!existsSync(uvicorn)) {
  console.error("The server's venv is missing: run the install lines in README.md, "Run it", first.");
  process.exit(1);
}

const serverArgs = ["worlds_into_games.api.app:app", "--reload", "--reload-dir", "server/src", "--app-dir", "server/src"];
if (existsSync(join(root, "server", ".env"))) serverArgs.push("--env-file", "server/.env");
const serverEnv = mode ? { ...process.env, ARBITER: mode } : process.env;

const children = [
  start("server", uvicorn, serverArgs, { env: serverEnv }),
  // npm is a .cmd script on Windows, which Node starts only through a shell.
  start("client", "npm", ["--prefix", "client", "run", "dev"], { shell: windows }),
];

let stopping = false;
function stopAll(code) {
  if (stopping) return;
  stopping = true;
  for (const child of children) {
    if (child.exitCode !== null) continue;
    // On Windows a shell-started child's own children survive a plain kill.
    if (windows) spawn("taskkill", ["/pid", String(child.pid), "/t", "/f"], { stdio: "ignore" });
    else child.kill("SIGTERM");
  }
  process.exitCode = code;
}

function start(name, command, args, options) {
  const child = spawn(command, args, { cwd: root, stdio: ["ignore", "pipe", "pipe"], ...options });
  const label = `[${name}] `;
  for (const stream of [child.stdout, child.stderr]) {
    let rest = "";
    stream.on("data", (chunk) => {
      const lines = (rest + chunk.toString()).split(/\r?\n/);
      rest = lines.pop();
      for (const line of lines) process.stdout.write(label + line + "\n");
    });
    stream.on("end", () => rest && process.stdout.write(label + rest + "\n"));
  }
  child.on("exit", (code) => {
    if (!stopping) console.log(`${label}stopped (exit ${code ?? "signal"}); stopping the rest.`);
    stopAll(code ?? 1);
  });
  return child;
}

process.on("SIGINT", () => stopAll(0));
process.on("SIGTERM", () => stopAll(0));
