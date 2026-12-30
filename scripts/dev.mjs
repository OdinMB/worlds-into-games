// `npm run dev -- [live|haiku|rehearsal] [world]`: the game server and the client's dev server together, for
// playing locally. The words stand in either order (dev-args.mjs). Without the first, ARBITER decides, else
// the live arbiter (ADR-0025). Without the second, SETTING in the shell names the world, and otherwise the
// owner's site is started, with its first game. A world that is named is a game alone (ADR-0065).
//
// The server reads server/.env through uvicorn's --env-file when the file exists; a variable already set in
// the shell wins over the file. Only the world never comes from there, since the client can't see that file.
//
// The world's file for the page is written first, and again after every change to the world's texts
// (world-watch.mjs). The server starts again with each, and with a change to its code. uvicorn's own --reload
// is not used: on Windows it stops the old server by sending Ctrl+C to everything in the terminal, which
// stopped the client and this script too, and in a terminal of its own it waits without an end.
//
// Ctrl+C stops everything; if the client stops, or the server can't start, the other is stopped too.

import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { readArgs } from "./dev-args.mjs";
import { start, stop } from "./programs.mjs";
import { ROOT, venvProgram, WINDOWS } from "./venv.mjs";
import { watchFiles } from "./watch.mjs";
import { buildWorld, watchWorld, WORLDS } from "./world-watch.mjs";

/** The world whose folder is built and watched where none is named: the site's first, which the client shows
 * then (client/world/site.ts). The server holds all of the site's. */
const DEFAULT_WORLD = JSON.parse(readFileSync(join(WORLDS, "site.json"), "utf-8"))[0].world;
const SERVER_CODE = join(ROOT, "server", "src");

/** What Vite prints for each question the page asks a server that isn't there. */
const UNANSWERED = /http proxy error|ECONNREFUSED|ECONNRESET|^\s+at .*\(node:/;

let server;
let client;
let answering = false;
let stopping = false;
/** The last restart asked for, so that two never overlap. */
let restarted = Promise.resolve();
/** Resolved once the game can be played for the first time. */
const playing = Promise.withResolvers();

process.on("SIGINT", () => stopAll(0));
process.on("SIGTERM", () => stopAll(0));
// The terminal's window was closed.
process.on("SIGHUP", () => stopAll(0));
// Whatever goes wrong here, nothing may be left running that nobody sees.
process.on("uncaughtException", (error) => {
  console.error(`\n\`npm run dev\` can't go on: ${error.message}`);
  if (error.syscall?.startsWith("spawn")) console.error('Run the install lines in README.md, under "Run it", again.');
  stopAll(1);
});

const { mode, world } = asked();
const name = world ?? DEFAULT_WORLD;

if (!existsSync(join(ROOT, "client", "node_modules"))) {
  console.error("The client is not installed yet: run `npm run client:install` first.");
  process.exit(1);
}

console.log(`Getting ${name} ready. This takes a few seconds.`);
// From before the first build on, so that no change is missed; one made meanwhile is taken on afterwards.
watchWorld(name, async () => {
  await playing.promise;
  await takeOn();
});
watchFiles(SERVER_CODE, (file) => file.endsWith(".py"), async () => {
  await playing.promise;
  await restartServer();
});
const inTheWay = await buildWorld(name);
if (inTheWay !== null) {
  console.error(`\n${inTheWay}`);
  process.exit(1);
}
startServer();

function asked() {
  const worlds = readdirSync(WORLDS, { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? [entry.name] : []));
  try {
    return readArgs(process.argv.slice(2), process.env, worlds);
  } catch (error) {
    console.error(error.message);
    process.exit(2);
  }
}

function startServer() {
  const args = ["worlds_into_games.api.app:app", "--app-dir", "server/src"];
  // Or a page that is open and follows a story would keep the old server from ending.
  args.push("--timeout-graceful-shutdown", "1");
  if (existsSync(join(ROOT, "server", ".env"))) args.push("--env-file", "server/.env");
  // An empty SETTING names no world, and keeps one in server/.env from counting.
  const env = { ...process.env, SETTING: world ?? "", WORLDS_DIR: WORLDS, PYTHONIOENCODING: "utf-8" };
  if (mode !== undefined) env.ARBITER = mode;

  let reason = "";
  const child = start("server", venvProgram("uvicorn"), args, { env }, (line) => {
    // The last error is the one that says why.
    reason = /^(?:\w+\.)*\w*(?:Error|Exception): (.+)/.exec(line)?.[1] ?? reason;
    if (line.includes("error while attempting to bind")) {
      reason = "Something else on this computer uses its port, 8000. If it is a game you started earlier, stop that first.";
    }
    // Said last, once it has its port. The page would wait for ever for a server that can't start.
    if (!line.includes("Uvicorn running on")) return;
    answering = true;
    if (client === undefined) startClient();
  });
  server = child;
  child.on("close", () => {
    if (stopping || child !== server) return;
    answering = false;
    if (client === undefined) {
      // Its advice names no world, since it doesn't know how it was started.
      const advice = world === undefined ? reason : reason.replace(/npm run dev -- \w+/g, `$& ${world}`);
      console.error(`\nThe server can't start. ${advice}`);
      stopAll(1);
    } else {
      console.log("[server] stopped. It starts again with the next change to the world or the code.");
    }
  });
}

function restartServer() {
  restarted = restarted.then(async () => {
    const old = server;
    // From here on its end is no news.
    server = undefined;
    answering = false;
    await stop(old);
    if (!stopping) startServer();
  });
  return restarted;
}

function startClient() {
  const env = { ...process.env };
  if (world === undefined) delete env.SETTING;
  else env.SETTING = world;
  // npm is a .cmd script on Windows, which Node starts only through a shell, as one line.
  const npm = ["npm", "--prefix", "client", "run", "dev"];
  const [command, ...args] = WINDOWS ? [npm.join(" ")] : npm;
  const said = (line) => {
    // Vite takes another port where its own is in use.
    const address = /Local:\s+(\S+)/.exec(line)?.[1];
    if (address !== undefined) console.log(`\nPlay ${name}: ${address}play/\nCtrl+C stops the game.\n`);
  };
  const skips = (line) => !answering && UNANSWERED.test(line);
  client = start("client", command, args, { env, shell: WINDOWS }, said, skips);
  client.on("close", () => {
    if (!stopping) console.log("[client] stopped; stopping the server too.");
    stopAll(1);
  });
  playing.resolve();
}

/** Takes on a change to the world's texts, or says why not. */
async function takeOn() {
  const problems = await buildWorld(name);
  if (stopping) return;
  if (problems === null) {
    console.log("[world] Your change is in. The game starts again with it.");
    await restartServer();
  } else {
    console.log(`[world] ${problems.replaceAll("\n", "\n[world] ")}\n[world] Until then the game goes on without your change.`);
  }
}

async function stopAll(code) {
  if (stopping) return;
  stopping = true;
  await Promise.all([stop(server), stop(client)]);
  process.exit(code);
}
