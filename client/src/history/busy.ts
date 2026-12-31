// Which History entries are busy: too long for a compact page, where the road band leaves an
// entry's placard room for six lines, or five and the dashed rule of the visit to the resting
// place before it. A busy entry keeps its headline there, its Gained and Lost lines one line each
// and who stayed behind, and a Read chip opens the whole entry in a reading; a wider book writes
// it out whole. Both forms are drawn and the book's container query shows one (ADR-0026). The rule
// counts lines, it measures no pixels: each line is reckoned by the characters of the words the
// page writes, at what a compact page fits (measured at 844x390, a 722px book: about 38 characters
// beside a mark, 52 in an italic line of the visit, kept a little under). A visit that took no
// action adds nothing; each action taken is reckoned by its words as History writes them
// (rest/words.ts), and a recon's line is followed by each of its finds, reckoned the same way.

import type { HistoryEntry, RestLine } from '../api/types'
import { consequenceLabel, counted, GIVEN_UP, type Names } from '../book/names'
import { takenWords } from '../rest/words'

/** The lines an entry's placard holds on a compact page, above Read it again and the road. */
const COMPACT_LINES = 6

/** Characters to a compact line beside a Gained, Lost or Given up mark, its label included. */
const MARKED_CHARS = 36

/** Characters to a compact italic line of the visit. */
const VISIT_CHARS = 48

const wrapped = (characters: number, perLine: number) => Math.max(1, Math.ceil(characters / perLine))

/** The lines one action taken takes, its finds included. */
function actionLines(line: RestLine, named: Names): number {
  const { said, finds } = takenWords(line, named)
  return finds.reduce((n, find) => n + wrapped(find.length, VISIT_CHARS), wrapped(said.length, VISIT_CHARS))
}

/** The lines of the visit before the crossing: its rule and each action taken; none for a visit
 * that took nothing, or none at all. */
function visitLines(entry: HistoryEntry, named: Names): number {
  const taken = entry.rest?.taken ?? []
  if (taken.length === 0) return 0
  return taken.reduce((n, line) => n + actionLines(line, named), 1)
}

function lines(entry: HistoryEntry, named: Names): number {
  const marked = [
    ...entry.gained.map((line) => `${consequenceLabel('gained')} ${line}`),
    ...entry.lost.map((line) => `${consequenceLabel('lost')} ${line}`),
    ...(entry.spent.length > 0 ? [`${GIVEN_UP} ${entry.spent.join(', ')}`] : []),
  ]
  return (
    marked.reduce((n, line) => n + wrapped(line.length, MARKED_CHARS), 0) +
    entry.stayed_behind.length +
    visitLines(entry, named)
  )
}

/** Whether the entry is too long for a compact page. */
export function isBusy(entry: HistoryEntry, named: Names): boolean {
  return lines(entry, named) > COMPACT_LINES
}

/** The lines a busy entry's compact headline has room for above Read it again and the road: its
 * Gained and Lost lines, one each, and a line per member who stayed behind. Four was the most
 * checked at 844x390; three consequences and three left behind ran about two lines past it. */
const HEADLINE_LINES = 4

/** Whether a busy entry's compact headline leaves who stayed behind to its chip, as its Gained and
 * Lost lines and theirs together would outgrow the headline's room. */
export function foldsStayedBehind(entry: HistoryEntry): boolean {
  const stayed = entry.stayed_behind.length
  return stayed > 0 && entry.gained.length + entry.lost.length + stayed > HEADLINE_LINES
}

/** The chip's line: what the compact page leaves out of a busy entry, "given up · 2 actions" and
 * who stayed behind where the headline folds them ("3 stayed behind"), or only the rest of its
 * Gained and Lost lines. */
export function leftOut(entry: HistoryEntry): string {
  const actions = [
    entry.spent.length > 0 ? 'given up' : null,
    counted(entry.rest?.taken.length ?? 0, 'action', 'actions'),
  ].filter((part) => part !== null)
  const stayed = foldsStayedBehind(entry) ? [`${entry.stayed_behind.length} stayed behind`] : []
  return [actions.length > 0 ? actions.join(' · ') : 'gained and lost in full', ...stayed].join(' · ')
}
