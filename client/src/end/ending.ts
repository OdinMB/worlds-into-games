// How a run's end is said, on the end page and in the kept story: which end it was, its line, and one line
// for each of the crew: arriving, still walking, or staying behind at a threshold (never a death). The
// sentences are the world's.

import type { HistoryEntry, Member } from '../api/types'
import type { EndedRun } from '../book/bookData'
import type { Names } from '../book/names'
import { fill, words } from '../world/world'

/** The threshold at `index`, by name, where it was crossed. */
export function thresholdName(history: HistoryEntry[], index: number | null): string {
  return history.find((entry) => entry.index === index)?.name ?? 'the last threshold'
}

const arrived = (run: EndedRun): boolean => run.end.reason === 'arrived'

/** Which end it was, as a title. */
export function endTitle(run: EndedRun): string {
  return arrived(run) ? words.arrived_title : words.failed_title
}

/** The end in a sentence; a road that ended early names the threshold it ended at. */
export function endLine(run: EndedRun): string {
  if (arrived(run)) return words.arrived
  return fill(words.failed, { place: thresholdName(run.history, run.end.at) })
}

/** What became of one of the crew. */
export function crewLine(member: Member, run: EndedRun, named: Names): string {
  const name = named.crew(member.member)
  if (member.status === 'lost') return `${name} stayed behind at ${thresholdName(run.history, member.lost_at)}.`
  return fill(arrived(run) ? words.arrived_member : words.failed_member, { name })
}
