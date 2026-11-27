// Which spread is open, and where it sits in the book. The URL's hash names the spread, as the
// style kit's routes do; the run decides what a hash may open, and the URL is rewritten to the
// spread that opened, so the two never disagree.

import { useCallback, useEffect, useSyncExternalStore } from 'react'

import type { RunView } from '../api/types'
import type { Playback } from '../episode/playback'
import { historyPageOf, historySpreadCount } from '../history/pages'

/** The episode's spreads: its steps, and what follows the threshold. */
export type EpisodeRoute = { kind: 'step'; n: number } | { kind: 'told' }

export type Route =
  | { kind: 'challenge' }
  | { kind: 'camp' }
  /** `page` counts spreads back from the newest crossing: 1 is the newest two. */
  | { kind: 'history'; page: number }
  | { kind: 'crew'; id: string }
  /** The live telling's spreads. */
  | EpisodeRoute
  /** A crossed threshold read again, `crossing` counted from 1 in road order. */
  | { kind: 'past'; crossing: number; part: EpisodeRoute }
  /** The run's end. */
  | { kind: 'end' }

export type PastRoute = Extract<Route, { kind: 'past' }>

export type Tab = 'history' | 'challenge' | 'camp' | 'end'

/** The steps an episode has. */
export const STEPS = 3

export const CAMP: Route = { kind: 'camp' }
export const END: Route = { kind: 'end' }
export const FIRST_STEP: EpisodeRoute = { kind: 'step', n: 1 }
const NEWEST_HISTORY: Route = { kind: 'history', page: 1 }

function positive(text: string): number | null {
  if (!/^[1-9]\d*$/.test(text)) return null
  return Number(text)
}

/** A re-reading's hash, `past-<crossing>-step-<n>` or `past-<crossing>-told`; its own pattern,
 * as `history-<page>` counts spreads, not crossings. */
const PAST = /^past-([1-9]\d*)-(?:step-([1-9]\d*)|told)$/

function parsePast(h: string): Route | null {
  const [match, crossing, step] = PAST.exec(h) ?? []
  if (match === undefined) return null
  if (step === undefined) return { kind: 'past', crossing: Number(crossing), part: { kind: 'told' } }
  const n = Number(step)
  return n > STEPS ? null : { kind: 'past', crossing: Number(crossing), part: { kind: 'step', n } }
}

/** The route a hash names, or null for one the book does not know. */
export function parseHash(hash: string): Route | null {
  const h = hash.replace(/^#/, '')
  if (h === 'challenge' || h === 'camp' || h === 'told' || h === 'end') return { kind: h }
  if (h === 'history') return { kind: 'history', page: 1 }
  if (h.startsWith('past-')) return parsePast(h)
  const [, kind, rest] = /^(history|crew|step)-(.+)$/.exec(h) ?? []
  if (kind === 'crew') return { kind: 'crew', id: rest }
  const n = rest === undefined ? null : positive(rest)
  if (n === null) return null
  return kind === 'history' ? { kind: 'history', page: n } : { kind: 'step', n }
}

export function toHash(route: Route): string {
  switch (route.kind) {
    case 'challenge':
    case 'camp':
    case 'told':
    case 'end':
      return `#${route.kind}`
    case 'history':
      return route.page === 1 ? '#history' : `#history-${route.page}`
    case 'crew':
      return `#crew-${route.id}`
    case 'step':
      return `#step-${route.n}`
    case 'past':
      return `#past-${route.crossing}-${route.part.kind === 'told' ? 'told' : `step-${route.part.n}`}`
  }
}

/** Whether a route is one of the live telling's spreads (a re-reading is not). */
export function isEpisode(route: Route): route is EpisodeRoute {
  return route.kind === 'step' || route.kind === 'told'
}

function walking(run: RunView): string[] {
  return run.crew.filter((member) => member.status !== 'lost').map((member) => member.member)
}

function historySpreads(run: RunView): number {
  return historySpreadCount(run.history.length)
}

/**
 * The spread drawn for a route, as far as the telling has come: a step not yet told draws the
 * last there is (step 1 while waiting), the told page the last step until the telling is told or
 * untold. Only the drawing waits; the route, and so the URL, keeps the reader's place, and the
 * book turns to it once it arrives (after a reload's replay, or a step whose title is still
 * streaming when Read on is pressed).
 */
export function drawn(route: Route, playback: Playback): Route {
  if (!isEpisode(route)) return route
  const last: EpisodeRoute = { kind: 'step', n: Math.max(1, playback.steps.length) }
  if (route.kind === 'told') {
    return playback.status === 'told' || playback.status === 'untold' ? route : last
  }
  return route.n > playback.steps.length ? last : route
}

/**
 * The spread a route may open for this run. With no telling, a step or the told page opens Camp;
 * during one, Challenge (and a hash the book does not know) opens the step the reader last
 * opened, `lastStep`. An episode route is kept as asked; `drawn` says what shows of it yet. A
 * member not walking opens Camp, a History page past the oldest opens the oldest, and a
 * re-reading of a threshold not crossed opens the newest History spread. A hash the book does not
 * know opens Camp at a night. The run end opens Camp until the run has ended; then every route
 * but History and its re-readings opens the run end.
 */
export function resolve(
  asked: Route | null,
  run: RunView,
  lastStep: EpisodeRoute,
): Route {
  const ended = run.phase === 'ended'
  if (asked?.kind === 'history') {
    return { kind: 'history', page: Math.min(asked.page, historySpreads(run)) }
  }
  if (asked?.kind === 'past') return asked.crossing <= run.history.length ? asked : NEWEST_HISTORY
  if (ended) return END
  const telling = run.phase === 'telling'
  if (asked === null) return telling ? lastStep : CAMP
  switch (asked.kind) {
    case 'step':
    case 'told':
      return telling ? asked : CAMP
    case 'challenge':
      return telling ? lastStep : asked
    case 'crew':
      return walking(run).includes(asked.id) ? asked : CAMP
    case 'camp':
    case 'end':
      return CAMP
  }
}

/** A re-reading's place within its History spread's: its steps in order, then its told page,
 * all before the next newer spread. */
function pastOffset(part: EpisodeRoute): number {
  return (part.kind === 'step' ? part.n : STEPS + 1) / (STEPS + 2)
}

/** A spread's place in the book's order: History (older spreads first, each followed by the
 * re-readings of its crossings), Challenge, the steps, the told page, Camp, the walking crew in
 * camp-line order (`crew`), and the run end last. `historyLength` is the crossings made. */
export function rank(route: Route, crew: string[], historyLength: number): number {
  switch (route.kind) {
    case 'history':
      return -route.page
    case 'past':
      return -historyPageOf(route.crossing, historyLength) + pastOffset(route.part)
    case 'challenge':
      return 0
    case 'step':
      return route.n
    case 'told':
      return STEPS + 1
    case 'camp':
      return STEPS + 2
    case 'crew':
      return STEPS + 3 + Math.max(0, crew.indexOf(route.id))
    case 'end':
      return STEPS + 3 + crew.length
  }
}

export function tabOf(route: Route): Tab {
  switch (route.kind) {
    case 'history':
    case 'past':
      return 'history'
    case 'challenge':
    case 'step':
    case 'told':
      return 'challenge'
    case 'camp':
    case 'crew':
      return 'camp'
    case 'end':
      return 'end'
  }
}

/** The History spread a re-reading turns back to, which holds its crossing. */
export function historyOf(route: PastRoute, historyLength: number): Route {
  return { kind: 'history', page: historyPageOf(route.crossing, historyLength) }
}

/** The left page's number for a route's spread; its right page is the next. The spreads count
 * up in the book's order, the History spreads first, from page 2; a re-reading carries the
 * folio of the History spread it came from. */
export function folio(route: Route, run: RunView): number {
  const shown = route.kind === 'past' ? historyOf(route, run.history.length) : route
  return 2 * (historySpreads(run) + rank(shown, walking(run), run.history.length)) + 2
}

/** Which way the book turns from one spread to another: 1 forward, -1 back. */
export function direction(from: Route, to: Route, run: RunView): 1 | -1 {
  const crew = walking(run)
  const length = run.history.length
  return rank(to, crew, length) >= rank(from, crew, length) ? 1 : -1
}

// --- the hash, as React reads it ---

const listeners = new Set<() => void>()

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  window.addEventListener('hashchange', listener)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('hashchange', listener)
  }
}

function currentHash(): string {
  return window.location.hash
}

function replaceHash(hash: string): void {
  window.history.replaceState(null, '', hash)
  for (const listener of listeners) listener()
}

/**
 * The open spread: the hash's route as `open` resolves it, or null where the book is not open
 * (`open` returns null). When the resolved route differs from the hash, the hash is rewritten
 * in place. `navigate` opens a route as a new history entry.
 */
export function useRoute(open: (asked: Route | null) => Route | null): {
  route: Route | null
  navigate: (route: Route) => void
} {
  const hash = useSyncExternalStore(subscribe, currentHash)
  const route = open(parseHash(hash))
  const wanted = route === null ? null : toHash(route)
  useEffect(() => {
    if (wanted !== null && wanted !== hash) replaceHash(wanted)
  }, [wanted, hash])
  const navigate = useCallback((to: Route) => {
    window.location.hash = toHash(to)
  }, [])
  return { route, navigate }
}
