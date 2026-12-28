// Which run is this browser's: its random id, kept from one visit to the next. The id is the only
// way to a run (ADR-0048), so a browser that forgets it has no run, and it says nothing about who
// is playing.

import { readStored, writeStored } from '../storage'

const KEY = 'salt-caravan.run'

/** A run's id as the server makes them (`is_run_id` in run/store.py checks it more closely). */
const RUN_ID = /^[0-9a-f]{32}$/

/** The id of this browser's run, or null where it has none: anything stored that is no run id
 * never reaches a request. */
export function ownRun(): string | null {
  const stored = readStored(KEY)
  return stored !== null && RUN_ID.test(stored) ? stored : null
}

export function keepRun(id: string): void {
  writeStored(KEY, id)
}

/** Forgets the run with this id. Another one, which a second tab has begun since, stays. */
export function forgetRun(id: string): void {
  if (ownRun() === id) writeStored(KEY, null)
}
