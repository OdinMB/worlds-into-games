// Which History entries are busy: too long for a compact page, where the road band leaves an
// entry's placard room for six lines, or five and the night's dashed rule. A busy entry keeps its
// headline there, its Gained and Lost lines one line each and who stayed behind, and a Read chip
// opens the whole entry in a reading; a wider book writes it out whole. Both forms are drawn and
// the book's container query shows one (ADR-0026). The rule counts lines, it measures nothing:
// each line is reckoned by its characters, at what a compact page fits (measured at 844x390, a
// 722px book: about 38 characters beside a mark, 52 in a night's italic line, kept a little under).

import type { HistoryEntry } from '../api/types'
import { counted } from '../book/names'

/** The lines an entry's placard holds on a compact page, above Read it again and the road. */
const COMPACT_LINES = 6

/** Characters to a compact line beside a Gained, Lost or Given up mark, its label included. */
const MARKED_CHARS = 36

/** Characters to a compact line of the night, in italic. */
const NIGHT_CHARS = 48

/** What a clue's line adds to its words: "Amastan remembered: “…”". */
const CLUE_FRAME = 22

/** A Tend line ("Tiziri tended Amastan, the item waived by a good word.") runs to two. */
const TEND_LINES = 2

const wrapped = (characters: number, perLine: number) => Math.max(1, Math.ceil(characters / perLine))

function lines(entry: HistoryEntry): number {
  const marked = [
    ...entry.gained.map((line) => `Gained: ${line}`),
    ...entry.lost.map((line) => `Lost: ${line}`),
    ...(entry.spent.length > 0 ? [`Given up: ${entry.spent.join(', ')}`] : []),
  ]
  const night = entry.jobs.length + entry.clues.length > 0
  return (
    marked.reduce((n, line) => n + wrapped(line.length, MARKED_CHARS), 0) +
    entry.stayed_behind.length +
    entry.jobs.reduce((n, job) => n + (job.kind === 'tend' ? TEND_LINES : 1), 0) +
    entry.clues.reduce((n, clue) => n + wrapped(clue.wording.length + CLUE_FRAME, NIGHT_CHARS), 0) +
    (night ? 1 : 0)
  )
}

/** Whether the entry is too long for a compact page. */
export function isBusy(entry: HistoryEntry): boolean {
  return lines(entry) > COMPACT_LINES
}

/** The chip's line: what the compact page leaves out of a busy entry, "given up · 2 jobs ·
 * 1 clue", or only the rest of its Gained and Lost lines. */
export function leftOut(entry: HistoryEntry): string {
  const parts = [
    entry.spent.length > 0 ? 'given up' : null,
    counted(entry.jobs.length, 'job', 'jobs'),
    counted(entry.clues.length, 'clue', 'clues'),
  ].filter((part) => part !== null)
  return parts.length > 0 ? parts.join(' · ') : 'gained and lost in full'
}
