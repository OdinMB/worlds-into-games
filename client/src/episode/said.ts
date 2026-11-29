// Whether what the crew said is too long for a compact told page. The told page writes each
// forward member's line after the crossing under its picture, and the picture gives way to it;
// on a compact page a debrief too long for that room opens from a Read chip instead, and a wider
// book writes it out. Both forms are drawn and the book's container query shows one (ADR-0026).
// The rule counts lines, it measures no pixels: each speaker's line is one paragraph, the name and
// then the line in quotes, reckoned by its characters at what a compact line fits. Calibrated at
// 844x390 (a 722px book) with three lines of about 120 to 140 characters, which took three lines
// each there with the picture at 88px; change it if the told page's room or its type changes.

import type { Aftermath } from '../api/types'
import type { Names } from '../book/names'

/** The lines a compact told page holds for what the crew said, below its label and above the
 * foot's ticket, with the picture squeezed away (measured: about 13 fit). */
export const COMPACT_LINES = 12

/** Characters to a compact line of what the crew said, the speaker's name included (measured:
 * about 49 fit; kept a little under). */
export const LINE_CHARS = 46

const wrapped = (characters: number, perLine: number) => Math.max(1, Math.ceil(characters / perLine))

/** The paragraph a compact page writes for one speaker: the name, then the line in quotes. */
function paragraph({ member, line }: Aftermath['debrief'][number], named: Names): string {
  return `${named.crew(member)} “${line}”`
}

/** Whether what the crew said is too long for a compact told page. */
export function saidIsLong(debrief: Aftermath['debrief'], named: Names): boolean {
  const lines = debrief.reduce((n, said) => n + wrapped(paragraph(said, named).length, LINE_CHARS), 0)
  return lines > COMPACT_LINES
}
