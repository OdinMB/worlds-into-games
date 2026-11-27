// Past episodes as the client holds them. A crossed threshold's episode never changes, so each is
// fetched once per run and crossing and kept for the session in a module-level cache, which both
// pages of a re-reading and the page turn's copies of them share; a failed fetch is tried again
// the next time a page asks for it.

import { useEffect, useSyncExternalStore } from 'react'

import { getPast, wordsOf } from '../api/client'
import type { PastView } from '../api/types'
import { fromParts, type Playback } from '../episode/playback'

export type Past =
  | { kind: 'loading' }
  | { kind: 'read'; view: PastView; playback: Playback }
  | { kind: 'failed'; problems: string[] }

const LOADING: Past = { kind: 'loading' }

const cache = new Map<string, Past>()
const listeners = new Set<() => void>()

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function keep(key: string, past: Past): void {
  cache.set(key, past)
  for (const listener of listeners) listener()
}

function load(runId: string, crossing: number, key: string): void {
  const held = cache.get(key)
  if (held !== undefined && held.kind !== 'failed') return
  keep(key, LOADING)
  getPast(runId, crossing - 1).then(
    (view) => keep(key, { kind: 'read', view, playback: fromParts(view.parts, view.told) }),
    (error: unknown) => keep(key, { kind: 'failed', problems: wordsOf(error) }),
  )
}

/** The run's crossing `crossing` (counted from 1) read again: loading, read, or the server's
 * words for why it could not be. */
export function usePast(runId: string, crossing: number): Past {
  const key = `${runId}:${crossing}`
  const past = useSyncExternalStore(subscribe, () => cache.get(key) ?? LOADING)
  useEffect(() => load(runId, crossing, key), [runId, crossing, key])
  return past
}
