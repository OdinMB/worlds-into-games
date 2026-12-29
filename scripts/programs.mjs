// Starts and ends the programs `npm run dev` runs side by side.

import { spawn } from "node:child_process";

import { ROOT, WINDOWS } from "./venv.mjs";

/** Until a program that doesn't end when asked is made to. */
const PATIENCE_MS = 5000;

/**
 * Starts a program and prints its lines under its `label`, but for those `skips` accepts; hands each printed
 * one to `onLine`, without the colours meant for a terminal.
 */
export function start(label, command, args, options, onLine, skips = () => false) {
  const child = spawn(command, args, {
    cwd: ROOT,
    stdio: ["ignore", "pipe", "pipe"],
    // On Windows, Ctrl+C then reaches the calling script alone, which ends the others in order.
    windowsHide: true,
    ...options,
  });
  for (const stream of [child.stdout, child.stderr]) {
    let rest = "";
    stream.setEncoding("utf-8").on("data", (text) => {
      const lines = (rest + text).split(/\r?\n/);
      rest = lines.pop();
      for (const line of lines) say(line);
    });
    stream.on("end", () => rest && say(rest));
  }
  function say(line) {
    const plain = line.replace(/\x1b\[[0-9;]*m/g, "");
    if (skips(plain)) return;
    console.log(`[${label}] ${line}`);
    onLine(plain);
  }
  return child;
}

/** Ends a program and what it started; resolves once it is gone. */
export function stop(child) {
  // One without a pid never started.
  if (child?.pid === undefined || child.exitCode !== null || child.signalCode !== null) return Promise.resolve();
  return new Promise((resolve) => {
    // On Windows a child's own children survive a plain kill.
    if (WINDOWS) spawn("taskkill", ["/pid", String(child.pid), "/t", "/f"], { stdio: "ignore", windowsHide: true });
    else child.kill("SIGTERM");
    const impatient = setTimeout(() => child.kill("SIGKILL"), PATIENCE_MS);
    child.on("exit", () => {
      clearTimeout(impatient);
      resolve();
    });
  });
}
