// Notices saved files, by looking again and again. Node's own watcher tells of changes at once, but on Linux it
// loses a file that an editor replaces instead of writing into it, and on some disks it tells of nothing.

import { readdirSync, statSync } from "node:fs";
import { join } from "node:path";

const EVERY_MS = 400;

/**
 * Calls `onChange`, which may take a while, after each change to those files anywhere in `folder` whose paths
 * in it `counts` accepts: one call at a time, and once more where a file was saved meanwhile. Close what it
 * returns to stop.
 */
export function watchFiles(folder, counts, onChange) {
  let known = state(folder, counts);
  let seen = known;
  let timer = setTimeout(look, EVERY_MS);
  async function look() {
    const now = state(folder, counts);
    // Twice the same, so that a file being written, or the last of many, is waited for.
    if (now !== known && now === seen) {
      known = now;
      await onChange();
    }
    seen = now;
    if (timer !== null) timer = setTimeout(look, EVERY_MS);
  }
  return {
    close() {
      clearTimeout(timer);
      timer = null;
    },
  };
}

/** The files and when each was last saved; nothing while the folder can't be read, as when it is gone. */
function state(folder, counts) {
  try {
    return readdirSync(folder, { recursive: true })
      .map((file) => file.replaceAll("\\", "/"))
      .filter(counts)
      .sort()
      .map((file) => {
        const { mtimeMs, size } = statSync(join(folder, file));
        return `${file} ${mtimeMs} ${size}`;
      })
      .join("\n");
  } catch {
    return "";
  }
}
