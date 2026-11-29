// What a crossing gained and lost, as the told page sums it up: every step's consequence in step
// order, each with whom it fell on, and from the crossing's History entry what the crew spent to
// meet its ask and who stayed behind there.

import type { Consequence, HistoryEntry } from '../api/types'
import type { Playback, Step } from './playback'

/** A Gained or Lost line, as the step that ended with it said it. */
export type CrossingLine = Consequence

export interface Crossing {
  lines: CrossingLine[]
  spent: string[]
  stayedBehind: string[]
}

/** The crossing told in `steps`, with what `entry`, its History entry, keeps of it; nothing
 * spent and no one behind without one. A step that ended with nothing, or has not ended, adds no
 * line. */
export function crossingOf(steps: Step[], entry: HistoryEntry | null): Crossing {
  return {
    lines: steps.flatMap((step) => (step.consequence === null ? [] : [step.consequence])),
    spent: entry?.spent ?? [],
    stayedBehind: entry?.stayed_behind ?? [],
  }
}

/** The crossing in a few words, the line of the chip that reads it on a compact book:
 * "1 gained · 2 lost · given up · 1 stayed behind", or "nothing gained or lost". */
export function crossingCount(crossing: Crossing): string {
  const count = (kind: CrossingLine['kind']) => crossing.lines.filter((line) => line.kind === kind).length
  const parts = [
    count('gained') > 0 && `${count('gained')} gained`,
    count('lost') > 0 && `${count('lost')} lost`,
    crossing.spent.length > 0 && 'given up',
    crossing.stayedBehind.length > 0 && `${crossing.stayedBehind.length} stayed behind`,
  ].filter((part): part is string => typeof part === 'string')
  return parts.length > 0 ? parts.join(' · ') : 'nothing gained or lost'
}

/** The History entry of the crossing a live telling just told: the last one of the run after it.
 * Null unless the telling was told, since after an untold one the last entry is an earlier
 * crossing; and for a re-reading, which has no run after it and takes its entry from History. */
export function crossingEntry(playback: Playback): HistoryEntry | null {
  if (playback.status !== 'told') return null
  return playback.after?.history.at(-1) ?? null
}
