// What sounds because it comes to lie open for the first time (ADR-0058): a threshold's encounter, on
// its Challenge spread, and the consequence of a live step, once its card shows. Asked of each spread
// that has landed, never of one still turning. A re-reading is silent, and so is a threshold whose
// telling was lost: its consequences do not count. Pure; audio/useBookSounds.ts holds what was heard.

import { isOpen } from '../book/bookData'
import type { Spread } from '../book/spread'
import { sameTelling, tellingOf, type LiveTelling } from '../episode/liveTelling'
import { endingOpen } from '../episode/reveal'
import { outcomeEffect, type Effect } from './files'

export interface Heard {
  /** The thresholds whose encounter was heard, by run and position. */
  encounters: ReadonlySet<string>
  /** The telling whose consequences `outcomes` counts, or null before the first. */
  telling: LiveTelling | null
  /** The steps of it whose consequence was heard. */
  outcomes: ReadonlySet<number>
}

export const nothingHeard: Heard = { encounters: new Set(), telling: null, outcomes: new Set() }

function challengeOpens(heard: Heard, { book: { run } }: Spread): { heard: Heard; effect: Effect | null } {
  const threshold = `${run.id}:${run.position}`
  if (!isOpen(run) || heard.encounters.has(threshold)) return { heard, effect: null }
  return {
    heard: { ...heard, encounters: new Set([...heard.encounters, threshold]) },
    effect: { kind: 'encounter', challenge: run.next.challenge.id },
  }
}

function stepOpens(heard: Heard, { book, view }: Spread, n: number): { heard: Heard; effect: Effect | null } {
  const { playback } = book
  const consequence = playback.steps.find((step) => step.turn === n)?.consequence ?? null
  const shown = view !== null && view.step === n && endingOpen(view)
  if (!shown || consequence === null || playback.status === 'untold') return { heard, effect: null }

  const telling = tellingOf(book)
  const outcomes = heard.telling !== null && sameTelling(heard.telling, telling) ? heard.outcomes : new Set<number>()
  if (outcomes.has(n)) return { heard, effect: null }
  return {
    heard: { ...heard, telling, outcomes: new Set([...outcomes, n]) },
    effect: outcomeEffect(consequence),
  }
}

/** What sounds as `spread` lies open, or nothing, and what has been heard with it. */
export function momentsOf(heard: Heard, spread: Spread): { heard: Heard; effect: Effect | null } {
  switch (spread.route.kind) {
    case 'challenge':
      return challengeOpens(heard, spread)
    case 'step':
      return stepOpens(heard, spread, spread.route.n)
    default:
      return { heard, effect: null }
  }
}
