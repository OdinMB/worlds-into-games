// What a run read again says about the one on show. When an answer is lost, to an action or in the
// middle of a telling, the run the server holds is the only witness: whether it still stands before
// the threshold, tells it or has crossed it, and so whether the action was taken (ADR-0050).

import type { RunView } from './types'

/** Where a run stands with regard to one of its thresholds. */
export type Standing = 'before' | 'telling' | 'past'

/** Where `fresh` stands with regard to the threshold at `position`: a run that has ended, or goes
 * on to a later threshold, is past it. */
export function standing(fresh: RunView, position: number): Standing {
  if (fresh.phase === 'ended' || fresh.position > position) return 'past'
  return fresh.phase === 'telling' ? 'telling' : 'before'
}

/** Whether a run read again says anything else than the one held. */
export function differs(held: RunView, fresh: RunView): boolean {
  return JSON.stringify(held) !== JSON.stringify(fresh)
}

/** Whether the server took an action on `held`, as the run read again shows it (null: over for this
 * browser); `unanswered` where the action got no answer at all, rather than a refusal. */
export type Taken = (held: RunView, fresh: RunView | null, unanswered: boolean) => boolean

/** A Set out was taken where its threshold is told or crossed, even where the answer is a refusal:
 * an earlier press may have been the one taken. */
export const setOutTaken: Taken = (held, fresh) =>
  fresh !== null && standing(fresh, held.position) !== 'before'

/** The end of a run was taken where the run is over. */
export const endTaken: Taken = (_held, fresh) => fresh === null

/** Any other action was taken where the run has changed, unless the server said it was not. */
export const changeTaken: Taken = (held, fresh, unanswered) =>
  unanswered && fresh !== null && differs(held, fresh)
