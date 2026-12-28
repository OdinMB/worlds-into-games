// What became of an action that failed. Where the failure leaves it open, the run is read again,
// once, and tells: the action itself is never sent a second time (ADR-0050).

import { readRun, Refused, Unreachable, Unsent } from './client'
import type { Taken } from './reread'
import type { RunView } from './types'

/** Whether a failed action leaves open how the run now stands: its answer was lost, or the server
 * refused it because the run is not where the page has it, or not there at all. One never sent
 * leaves the run as it was. */
function leavesDoubt(error: unknown): boolean {
  if (error instanceof Unsent) return false
  if (error instanceof Unreachable) return true
  return error instanceof Refused && (error.status === 409 || error.status === 404)
}

export interface Settled {
  /** The run as it now stands: the one held where nothing else is known, null where it is over for
   * this browser. */
  run: RunView | null
  /** The server took the action after all. */
  taken: boolean
}

/** Settles an action on `held` that failed with `error`, `taken` telling from the run read again
 * whether the server took it. That waits for the server however long it takes: until then nobody
 * knows how the run stands, and the next action must not be taken on a guess. */
export async function settle(held: RunView, error: unknown, taken: Taken): Promise<Settled> {
  if (!leavesDoubt(error)) return { run: held, taken: false }
  const fresh = await readRun(held.id).catch(() => held)
  return { run: fresh, taken: taken(held, fresh, error instanceof Unreachable) }
}
