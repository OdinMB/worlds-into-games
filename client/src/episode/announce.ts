// What a screen reader hears when a live telling's parts are revealed: the parts shown since the
// step was last heard (the first beat a page opens with among them), each beat's speaker and line
// and the step's ending as its card says it, in reading order. The book's live region speaks it
// (episode/useReader.ts); the pages show the same parts. A re-reading, shown whole, says nothing.

import type { Challenge, Consequence } from '../api/types'
import { consequenceLabel, speaksOf, type Names } from '../book/names'
import { QUIET } from '../book/paper'
import type { Step } from './playback'

/** What the wait says, on its page and to a screen reader, once Go on leads into the telling. */
export const READY = 'The teller is ready.'

/** How much of a step a screen reader has heard: its beats, and whether its ending. */
export interface Heard {
  beats: number
  ending: boolean
}

/** What a screen reader should hear of a step now shown as `now`: the beats shown since it last
 * heard the step (`before`; a step never heard, from its first), `from` up to `to`, and whether
 * the ending appeared; null when nothing new shows. */
export function newlyShown(
  before: Heard | undefined,
  now: Heard,
): { from: number; to: number; ending: boolean } | null {
  const from = before?.beats ?? 0
  const to = Math.max(from, now.beats)
  const ending = now.ending && !(before?.ending ?? false)
  if (to === from && !ending) return null
  return { from, to, ending }
}

/** The ending's words, as the consequence card or the quiet slip says them; a kept story writes them too
 * (end/keptPage.ts). */
export function endingWords(consequence: Consequence | null, challenge: Challenge, named: Names): string {
  if (consequence === null) return QUIET
  const label = consequenceLabel(consequence.kind)
  const target = consequence.target === null ? '' : ` (${speaksOf(consequence.target, challenge, named)})`
  return `${label} ${consequence.name}${target}`
}

/** The words for the parts of `step` just revealed: its beats from `from` up to `to`, then its
 * ending where it came with them. */
export function announcement(
  step: Step,
  revealed: { from: number; to: number; ending: boolean },
  challenge: Challenge,
  named: Names,
): string {
  const lines = step.beats
    .slice(revealed.from, revealed.to)
    .map((beat) => `${speaksOf(beat.actor, challenge, named)}: ${beat.line}`)
  if (revealed.ending) lines.push(endingWords(step.consequence, challenge, named))
  return lines.join(' ')
}
