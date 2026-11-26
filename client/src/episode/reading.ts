// Reading an episode a step at a time: the reader turns the page with Read on, which appears
// once the step on show has ended. The book never turns on its own.

import { STEPS, type EpisodeRoute } from '../book/route'
import type { Playback } from './playback'

/** Where Read on on step `step` turns to, or null while there is nowhere yet: the next step once
 * this one has ended, the told page from the last step once told, and from any step once untold. */
export function readOn(playback: Playback, step: number): EpisodeRoute | null {
  if (playback.status === 'untold') return { kind: 'told' }
  const here = playback.steps.find((s) => s.turn === step)
  if (here === undefined || !here.ended) return null
  if (playback.status === 'told' && step >= playback.steps.length) return { kind: 'told' }
  return step < STEPS ? { kind: 'step', n: step + 1 } : null
}
