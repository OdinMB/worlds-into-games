// Which spread is open, and where it sits in the book. The URL's hash names the spread, as the
// style kit's routes do; the run decides what a hash may open, and the URL is rewritten to the
// spread that opened, so the two never disagree.

import { useCallback, useEffect, useSyncExternalStore } from 'react'

import type { RunView } from '../api/types'
import { walking } from '../camp/night'
import type { Playback } from '../episode/playback'
import { historyPageOf, historySpreadCount } from '../history/pages'

/** The episode's spreads: its steps, and what follows the threshold. */
export type EpisodeRoute = { kind: 'step'; n: number } | { kind: 'told' }

export type Route =
  | { kind: 'challenge' }
  /** `page` counts spreads back from the newest crossing: 1 is the newest two. */
  | { kind: 'history'; page: number }
  /** The crew overview, at `#crew`. */
  | { kind: 'roster' }
  /** A walking member's page. */
  | { kind: 'crew'; id: string }
  /** The items overview. */
  | { kind: 'items' }
  /** The rites and customs overview. */
  | { kind: 'rites' }
  /** The live telling's spreads. */
  | EpisodeRoute
  /** A crossed threshold read again, `crossing` counted from 1 in road order. */
  | { kind: 'past'; crossing: number; part: EpisodeRoute }
  /** The run's end. */
  | { kind: 'end' }

export type PastRoute = Extract<Route, { kind: 'past' }>

/** A tab on the road; its id is the hash of the spread it opens. */
export type Tab = 'history' | 'challenge' | 'crew' | 'items' | 'rites' | 'end'

/** The steps an episode has. */
export const STEPS = 3

export const CHALLENGE: Route = { kind: 'challenge' }
const ROSTER: Route = { kind: 'roster' }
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
  if (h === 'challenge' || h === 'items' || h === 'rites' || h === 'told' || h === 'end') {
    return { kind: h }
  }
  if (h === 'crew') return { kind: 'roster' }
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
    case 'items':
    case 'rites':
    case 'told':
    case 'end':
      return `#${route.kind}`
    case 'roster':
      return '#crew'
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
 * The spread a route may open for this run. While the run is open, an ask with no spread of its
 * own (no hash, one the book does not know, Challenge, a step or the told page with no telling,
 * and the run end) opens Challenge at a night and, during a telling, the step the reader last
 * opened, `lastStep`, so the URL never passes through `#challenge` then. During a telling an
 * episode route is kept as asked; `drawn` says what shows of it yet. A member not walking opens
 * the crew overview; the overview, Items and Rites open as asked, during a telling too. A History
 * page past the oldest opens the oldest, and a re-reading of a threshold not crossed opens the
 * newest History spread. Once the run has ended, every route but History and its re-readings
 * opens the run end.
 */
export function resolve(
  asked: Route | null,
  run: RunView,
  lastStep: EpisodeRoute,
): Route {
  if (asked?.kind === 'history') {
    return { kind: 'history', page: Math.min(asked.page, historySpreadCount(run.history.length)) }
  }
  if (asked?.kind === 'past') return asked.crossing <= run.history.length ? asked : NEWEST_HISTORY
  if (run.phase === 'ended') return END
  const telling = run.phase === 'telling'
  const fallback = telling ? lastStep : CHALLENGE
  if (asked === null) return fallback
  switch (asked.kind) {
    case 'step':
    case 'told':
      return telling ? asked : fallback
    case 'challenge':
    case 'end':
      return fallback
    case 'crew':
      return walking(run).some((member) => member.member === asked.id) ? asked : ROSTER
    case 'roster':
    case 'items':
    case 'rites':
      return asked
  }
}

/** A re-reading's place within its History spread's: its steps in order, then its told page,
 * all before the next newer spread. */
function pastOffset(part: EpisodeRoute): number {
  return (part.kind === 'step' ? part.n : STEPS + 1) / (STEPS + 2)
}

/** A spread's place in the book's order: History (older spreads first, each followed by the
 * re-readings of its crossings), Challenge, the steps, the told page, the crew overview, the
 * walking crew in camp-line order (`crew`), Items, Rites, and the run end last. `historyLength`
 * is the crossings made. */
export function rank(route: Route, crew: string[], historyLength: number): number {
  const afterCrew = STEPS + 3 + crew.length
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
    case 'roster':
      return STEPS + 2
    case 'crew':
      return STEPS + 3 + Math.max(0, crew.indexOf(route.id))
    case 'items':
      return afterCrew
    case 'rites':
      return afterCrew + 1
    case 'end':
      return afterCrew + 2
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
    case 'roster':
    case 'crew':
      return 'crew'
    case 'items':
    case 'rites':
    case 'end':
      return route.kind
  }
}

/** The History spread a re-reading turns back to, which holds its crossing. */
export function historyOf(route: PastRoute, historyLength: number): Route {
  return { kind: 'history', page: historyPageOf(route.crossing, historyLength) }
}

/** Which way the book turns from one spread to another: 1 forward, -1 back. */
export function direction(from: Route, to: Route, run: RunView): 1 | -1 {
  const crew = walking(run).map((member) => member.member)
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
