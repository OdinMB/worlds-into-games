// Past episodes as the client holds them. A crossed threshold's episode never changes, so each is
// fetched once per run and crossing and kept for the session in a module-level cache, which both
// pages of a re-reading and the page turn's copies of them share; a failed fetch is tried again
// the next time a page asks for it. A fetch waits for a server asleep to wake (api/client.ts), and
// the page goes on loading meanwhile.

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
 * words for why it could not be. With no crossing (null) it loads nothing and stays loading, for
 * a caller that reads a re-reading only while one is open (episode/useReader.ts). */
export function usePast(runId: string, crossing: number | null): Past {
  const key = crossing === null ? null : `${runId}:${crossing}`
  const past = useSyncExternalStore(subscribe, () => (key === null ? LOADING : (cache.get(key) ?? LOADING)))
  useEffect(() => {
    if (crossing !== null && key !== null) load(runId, crossing, key)
  }, [runId, crossing, key])
  return past
}
