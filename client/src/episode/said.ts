// Whether what the crew said is too long to write out on the told page. The told page writes each
// forward member's line under the crossing, beside the speaker's bust; a debrief too long for a
// compact page's room under the crossing's chip opens from a Read chip instead, on every book: the
// crossing shares the right page with it, so a wider book has no more room in lines (episode.css
// runs the name on into the line up to a 960px book, where the 13px floor leaves the least).
// The rule counts lines, it measures no pixels: each speaker's line is one paragraph, the name and
// then the line in quotes, reckoned by its characters at what a compact line beside the bust fits,
// and a speaker takes at least the bust's height however short their words. Calibrated at 844x390
// (a 722px book), where three lines of about 130 characters stay written out (they took 4, 4 and 3
// lines there); change it if the told page's room, the bust or the type changes.

import type { Aftermath } from '../api/types'
import type { Names } from '../book/names'

/** The lines a compact told page holds for what the crew said, under the crossing's chip and
 * above the foot (measured: 224px under the label, 12.9 lines of 17.3px, less the gaps between
 * speakers). */
export const COMPACT_LINES = 12

/** Characters to a compact line of what the crew said beside the speaker's bust, the speaker's
 * name included (measured: about 42 to 44 fit, 233px of 13.5px type; kept a little under). */
export const LINE_CHARS = 40

/** The lines a speaker's bust stands as tall as on a compact book (episode.css: 2.56em, two lines
 * of 1.28), so each speaker counts at least these however short their words. */
export const BUST_LINES = 2

type Said = Aftermath['debrief'][number]

/** The paragraph a compact page writes for one speaker: the name, then the line in quotes. */
function paragraph({ member, line }: Said, named: Names): string {
  return `${named.crew(member)} “${line}”`
}

/** The lines one speaker takes on a compact page: their paragraph wrapped at a compact line, and
 * never fewer than the bust beside it. */
function speakerLines(said: Said, named: Names): number {
  return Math.max(BUST_LINES, Math.ceil(paragraph(said, named).length / LINE_CHARS))
}

/** Whether what the crew said is too long for a compact told page. */
export function saidIsLong(debrief: Aftermath['debrief'], named: Names): boolean {
  const lines = debrief.reduce((n, said) => n + speakerLines(said, named), 0)
  return lines > COMPACT_LINES
}
