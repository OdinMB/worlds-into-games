// The reader's pace: how the teller tells an encounter, one beat at a time on each tap (the
// default) or all at once, each beat shown as it arrives. It is kept in this browser, so it holds
// across visits on this device and nowhere else, and one store shares it with every page that
// reads it (the Settings spread and the reader). It stores only the pace the player set, no
// identifier. Storage can throw (a private mode, storage switched off, a sandboxed page), so every
// access is guarded: what cannot be read, or is not a pace, reads as one beat at a time, and a
// pace that cannot be written still holds in memory for this visit.

import { useSyncExternalStore } from 'react'

/** How the teller tells an encounter: one beat at a time, or all at once. */
export type Pace = 'one' | 'all'

const KEY = 'salt-caravan.pace'

const listeners = new Set<() => void>()

/** The pace held; null until first asked for, when it is read from storage. */
let held: Pace | null = null

/** This browser's storage, or null where there is none or it cannot be reached. */
function storage(): Storage | null {
  try {
    return globalThis.localStorage ?? null
  } catch {
    return null
  }
}

/** The pace stored in this browser: one beat at a time unless all at once is stored. */
function stored(): Pace {
  try {
    return storage()?.getItem(KEY) === 'all' ? 'all' : 'one'
  } catch {
    return 'one'
  }
}

/** The pace now, read from storage the first time it is asked for. */
export function getPace(): Pace {
  held ??= stored()
  return held
}

/** Sets the pace for this visit and the next, and tells every page that reads it. */
export function setPace(pace: Pace): void {
  held = pace
  try {
    storage()?.setItem(KEY, pace)
  } catch {
    // Not kept for the next visit; it still holds for this one.
  }
  for (const listener of listeners) listener()
}

/** Calls `listener` whenever the pace is set, until the returned function is called. */
export function subscribePace(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** The pace, the component drawing again whenever it is set. */
export function usePace(): Pace {
  // no server snapshot: the client is never rendered on a server
  return useSyncExternalStore(subscribePace, getPace)
}
