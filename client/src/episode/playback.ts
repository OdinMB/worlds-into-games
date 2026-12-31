// What the book shows of a telling, built from its events in order: waiting until the first
// part, then the steps as they open, fill with beats and close with their consequence, then the
// aftermath (told) or the failure (untold). A retold telling starts again from its first step.
// The run after the telling is kept apart from the aftermath, so a past episode read again
// (`fromParts`) has an aftermath and no run.

import type { Aftermath, BeatEvent, Consequence, PastPart, RunView, TellingEvent, UntoldEvent } from '../api/types'

export interface Step {
  turn: number
  title: string
  beats: BeatEvent[]
  consequence: Consequence | null
  ended: boolean
}

export interface Playback {
  status: 'waiting' | 'telling' | 'told' | 'untold'
  steps: Step[]
  restarts: number
  told: Aftermath | null
  untold: Pick<UntoldEvent, 'failure'> | null
  /** The run after the telling, told or untold; null until it ends, and for a past episode. */
  after: RunView | null
}

export const initialPlayback: Playback = {
  status: 'waiting',
  steps: [],
  restarts: 0,
  told: null,
  untold: null,
  after: null,
}

function withStep(state: Playback, turn: number, change: (step: Step) => Step): Playback {
  if (!state.steps.some((step) => step.turn === turn)) return state
  return {
    ...state,
    steps: state.steps.map((step) => (step.turn === turn ? change(step) : step)),
  }
}

/** Whether the book says the teller begins again: after a retold attempt, unless the telling
 * then ended untold, which begins nothing again. */
export function beginsAgain(state: Playback): boolean {
  return state.restarts > 0 && state.status !== 'untold'
}

export function playback(state: Playback, event: TellingEvent): Playback {
  switch (event.name) {
    case 'step': {
      const { turn, title } = event.data
      const step: Step = { turn, title, beats: [], consequence: null, ended: false }
      return { ...state, status: 'telling', steps: [...state.steps, step] }
    }
    case 'beat':
      return withStep(state, event.data.turn, (step) => ({
        ...step,
        beats: [...step.beats, event.data],
      }))
    case 'step-end':
      return withStep(state, event.data.turn, (step) => ({
        ...step,
        consequence: event.data.consequence,
        ended: true,
      }))
    case 'retold':
      return { ...state, status: 'waiting', steps: [], restarts: state.restarts + 1 }
    case 'told': {
      const { run, ...aftermath } = event.data
      return { ...state, status: 'told', told: aftermath, after: run }
    }
    case 'untold':
      return { ...state, status: 'untold', untold: { failure: event.data.failure }, after: event.data.run }
  }
}

/** A past episode read again: its stored parts through the same reducer as a live telling,
 * told whole with its aftermath. */
export function fromParts(parts: PastPart[], aftermath: Aftermath): Playback {
  const read = parts.reduce<Playback>(playback, initialPlayback)
  return { ...read, status: 'told', told: aftermath }
}
