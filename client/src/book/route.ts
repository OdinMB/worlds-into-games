// Which spread is open, and where it sits in the book. The URL's hash names the spread, as the
// style kit's routes do; the run decides what a hash may open, and the URL is rewritten to the
// spread that opened, so the two never disagree.

import { useCallback, useEffect, useSyncExternalStore } from 'react'

import type { RunView } from '../api/types'
import type { Playback } from '../episode/playback'

/** The episode's spreads: its steps, and what follows the threshold. */
export type EpisodeRoute = { kind: 'step'; n: number } | { kind: 'told' }

export type Route =
  | { kind: 'challenge' }
  | { kind: 'camp' }
  /** `page` counts spreads back from the newest crossing: 1 is the newest two. */
  | { kind: 'history'; page: number }
  | { kind: 'crew'; id: string }
  | EpisodeRoute

export type Tab = 'history' | 'challenge' | 'camp'

/** The steps an episode has. */
export const STEPS = 3

export const CAMP: Route = { kind: 'camp' }
export const FIRST_STEP: EpisodeRoute = { kind: 'step', n: 1 }

function positive(text: string): number | null {
  if (!/^[1-9]\d*$/.test(text)) return null
  return Number(text)
}

/** The route a hash names, or null for one the book does not know. */
export function parseHash(hash: string): Route | null {
  const h = hash.replace(/^#/, '')
  if (h === 'challenge' || h === 'camp' || h === 'told') return { kind: h }
  if (h === 'history') return { kind: 'history', page: 1 }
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
      return `#${route.kind}`
    case 'history':
      return route.page === 1 ? '#history' : `#history-${route.page}`
    case 'crew':
      return `#crew-${route.id}`
    case 'step':
      return `#step-${route.n}`
  }
}

export function isEpisode(route: Route): route is EpisodeRoute {
  return route.kind === 'step' || route.kind === 'told'
}

function walking(run: RunView): string[] {
  return run.crew.filter((member) => member.status !== 'lost').map((member) => member.member)
}

/** How many History spreads the book has: two crossings to a spread, and one placard spread
 * before any crossing. */
export function historySpreads(run: RunView): number {
  return Math.max(1, Math.ceil(run.history.length / 2))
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
 * member not walking opens Camp, and a History page past the oldest opens the oldest. A hash the
 * book does not know opens Camp at a night.
 */
export function resolve(
  asked: Route | null,
  run: RunView,
  lastStep: EpisodeRoute,
): Route {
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
    case 'history':
      return { kind: 'history', page: Math.min(asked.page, historySpreads(run)) }
    case 'camp':
      return asked
  }
}

/** A spread's place in the book's order: History (older spreads first), Challenge, the steps,
 * the told page, Camp, then the walking crew in camp-line order (`crew`). */
export function rank(route: Route, crew: string[]): number {
  switch (route.kind) {
    case 'history':
      return -route.page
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
  }
}

export function tabOf(route: Route): Tab {
  switch (route.kind) {
    case 'history':
      return 'history'
    case 'challenge':
    case 'step':
    case 'told':
      return 'challenge'
    case 'camp':
    case 'crew':
      return 'camp'
  }
}

/** The left page's number for a route's spread; its right page is the next. The spreads count
 * up in the book's order, the History spreads first, from page 2. */
export function folio(route: Route, run: RunView): number {
  return 2 * (historySpreads(run) + rank(route, walking(run))) + 2
}

/** Which way the book turns from one spread to another: 1 forward, -1 back. */
export function direction(from: Route, to: Route, run: RunView): 1 | -1 {
  const crew = walking(run)
  return rank(to, crew) >= rank(from, crew) ? 1 : -1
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
