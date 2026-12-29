// The programs of the server's virtual environment, which lie in another folder on Windows than elsewhere.

import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
export const WINDOWS = process.platform === "win32";

export const NOT_INSTALLED =
  'The server is not installed yet: run the install lines in README.md, under "Run it", first.';

/** The path of a program in the server's venv. Ends the script, saying what to do, where there is none. */
export function venvProgram(name) {
  const path = join(ROOT, "server", "venv", WINDOWS ? "Scripts" : "bin", WINDOWS ? `${name}.exe` : name);
  if (existsSync(path)) return path;
  console.error(NOT_INSTALLED);
  process.exit(1);
}
