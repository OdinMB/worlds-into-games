// What this browser keeps for the next visit, one text per key. Storage can throw (a private mode,
// storage switched off, a sandboxed page), so every access is guarded: what cannot be read reads as
// nothing stored, and what cannot be written is not kept.

/** This browser's storage, or null where there is none or it cannot be reached. */
function storage(): Storage | null {
  try {
    return globalThis.localStorage ?? null
  } catch {
    return null
  }
}

/** The text stored under `key`, or null where there is none. */
export function readStored(key: string): string | null {
  try {
    return storage()?.getItem(key) ?? null
  } catch {
    return null
  }
}

/** Stores `value` under `key`, or removes what is there with null. */
export function writeStored(key: string, value: string | null): void {
  try {
    if (value === null) storage()?.removeItem(key)
    else storage()?.setItem(key, value)
  } catch {
    // Not kept for the next visit.
  }
}
