// Where the keeping of a finished run's story stands, held outside the page: whoever turns to a crossing and
// back finds it as it is, and cannot start a second saving beside the first. It is one value, of the run last
// kept; any other run reads as idle.

import { useSyncExternalStore } from 'react'

import { countAction } from '../analytics'
import { useServer } from '../api/useServer'
import type { EndedRun } from '../book/bookData'
import { words } from '../world/world'
import { keepStory } from './keepStory'

/** `kept` goes by itself after a while; `failed` stands until the next press. */
export type Keeping = 'idle' | 'keeping' | 'kept' | 'failed'

interface Held {
  runId: string
  state: Keeping
}

/** How long the page says that the story was saved. */
const KEPT_MS = 8000

let held: Held | null = null
const listeners = new Set<() => void>()

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function hold(next: Held | null): void {
  held = next
  for (const listener of listeners) listener()
}

function stateOf(runId: string): Keeping {
  return held?.runId === runId ? held.state : 'idle'
}

/** Puts `next` in the place of `mine`, unless something else is held by now: another keeping has begun since,
 * and what became of this one is no longer the page's to say. */
function follow(mine: Held, next: Held | null): void {
  if (held === mine) hold(next)
}

function begin(run: EndedRun): void {
  if (stateOf(run.id) === 'keeping') return
  const keeping: Held = { runId: run.id, state: 'keeping' }
  const kept: Held = { runId: run.id, state: 'kept' }
  hold(keeping)
  keepStory(run).then(
    () => {
      follow(keeping, kept)
      countAction('Story saved', { game: import.meta.env.WORLD })
      setTimeout(() => follow(kept, null), KEPT_MS)
    },
    () => follow(keeping, { runId: run.id, state: 'failed' }),
  )
}

/** What the page's slip says: that the server is slow while it is waited for, or that nothing was saved. */
function problemsOf(state: Keeping, waking: boolean): string[] {
  if (state === 'keeping' && waking) return [words.slow_to_wake]
  return state === 'failed' ? [words.keep_failed] : []
}

/** Where the keeping of `run` stands, what the slip says of it, and `keep`, which begins it. */
export function useKeepStory(run: EndedRun): { state: Keeping; problems: string[]; keep: () => void } {
  const state = useSyncExternalStore(subscribe, () => stateOf(run.id))
  const waking = useServer() === 'waking'
  return { state, problems: problemsOf(state, waking), keep: () => begin(run) }
}
