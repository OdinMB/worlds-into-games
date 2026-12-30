// Which run is this browser's: its random id, kept from one visit to the next. The id is the only
// way to a run (ADR-0048), so a browser that forgets it has no run, and it says nothing about who
// is playing. Each game keeps its own, so a run in each can be open side by side; where no world is
// given, this build's is meant.

import { readStored, writeStored } from '../storage'

/** The key a run in `world` is kept under. The privacy page names it for every game of the site. */
export function runKey(world: string): string {
  return `${world.replaceAll('_', '-')}.run`
}

/** A run's id as the server makes them (`is_run_id` in run/store.py checks it more closely). */
const RUN_ID = /^[0-9a-f]{32}$/

/** The id of this browser's run, or null where it has none: anything stored that is no run id
 * never reaches a request. */
export function ownRun(world = import.meta.env.WORLD): string | null {
  const stored = readStored(runKey(world))
  return stored !== null && RUN_ID.test(stored) ? stored : null
}

export function keepRun(id: string, world = import.meta.env.WORLD): void {
  writeStored(runKey(world), id)
}

/** Forgets the run with this id. Another one, which a second tab has begun since, stays. */
export function forgetRun(id: string, world = import.meta.env.WORLD): void {
  if (ownRun(world) === id) writeStored(runKey(world), null)
}
