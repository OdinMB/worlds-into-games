// Which spread is open, and where it sits in the book, with the tabs on show. The URL's hash
// names the route, as the style kit's routes do; the run decides what a hash may open, and the
// URL is rewritten to the route that opened, so the two never disagree. Every crew member's route
// opens the one Crew spread (`spreadKey`). The Resting place spread and its tab exist only while
// the crew stand at a resting place whose visit is open; the Settings spread and its tab only
// while the run is open.

import { useCallback, useEffect, useSyncExternalStore } from 'react'

import type { RunView } from '../api/types'
import { walking } from '../items/holding'
import type { Playback } from '../episode/playback'
import { historyPageOf, historySpreadCount } from '../history/pages'

/** The episode's spreads: its steps, and what follows the threshold. */
export type EpisodeRoute = { kind: 'step'; n: number } | { kind: 'told' }

export type Route =
  | { kind: 'challenge' }
  /** The resting place the crew stand at, while its visit is open. */
  | { kind: 'rest' }
  /** `page` counts spreads back from the newest crossing: 1 is the newest two. */
  | { kind: 'history'; page: number }
  /** The Crew spread, showing a member's details on its right page. */
  | { kind: 'crew'; id: string }
  /** The items overview. */
  | { kind: 'items' }
  /** The rites and customs overview. */
  | { kind: 'rites' }
  /** The run's settings, beginning a new run among them. */
  | { kind: 'settings' }
  /** The live telling's spreads. */
  | EpisodeRoute
  /** A crossed threshold read again, `crossing` counted from 1 in road order. */
  | { kind: 'past'; crossing: number; part: EpisodeRoute }
  /** The run's end. */
  | { kind: 'end' }

export type PastRoute = Extract<Route, { kind: 'past' }>

/** A route as a hash asks for it: `#crew` names the Crew spread with no member yet, and
 * `resolve` picks one. */
export type Asked = Route | { kind: 'crew'; id: null }

/** A tab on the road; its id is the hash of the spread it opens. */
export type Tab = 'history' | 'rest' | 'challenge' | 'crew' | 'items' | 'rites' | 'settings' | 'end'

/** The steps an episode has. */
export const STEPS = 3

export const CHALLENGE: Route = { kind: 'challenge' }
export const REST: Route = { kind: 'rest' }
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

/** The route a hash asks for, or null for one the book does not know. */
export function parseHash(hash: string): Asked | null {
  const h = hash.replace(/^#/, '')
  if (
    h === 'challenge' ||
    h === 'rest' ||
    h === 'items' ||
    h === 'rites' ||
    h === 'settings' ||
    h === 'told' ||
    h === 'end'
  ) {
    return { kind: h }
  }
  if (h === 'crew') return { kind: 'crew', id: null }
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
    case 'rest':
    case 'items':
    case 'rites':
    case 'settings':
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

/** Whether the crew stand at a resting place whose visit is still open: its spread and its tab
 * exist only then. */
export function restOpen(run: RunView): boolean {
  return run.rest !== null && !run.rest.closed
}

/**
 * The spread the road going on opens, from a told or untold threshold: the run end once the run
 * has ended, the resting place where the told threshold led to one, else Challenge (after an
 * untold threshold the visit is closed).
 */
export function onward(run: RunView): Route {
  if (run.phase === 'ended') return END
  return restOpen(run) ? REST : CHALLENGE
}

/**
 * The route an ask may open for this run. While the run is open, an ask with no spread of its
 * own (no hash, one the book does not know, a step or the told page with no telling, the run end,
 * and the resting place with no open visit) opens what the road going on opens, `onward`: the
 * resting place while its visit is open, else Challenge; during a telling it opens the step the
 * reader last opened, `lastStep`, so the URL never passes through `#challenge` then. Challenge
 * opens Challenge, beside an open visit too, and `lastStep` during a telling. During a telling an
 * episode route is kept as asked; `drawn` says what shows of it yet. Crew opens the member asked
 * for, one who stayed behind too, and the first walking member in camp-line order for `#crew` or
 * someone not in the crew; with no one walking those open what an ask with no spread of its own opens. Crew, Items,
 * Rites, Settings and an open resting place open during a telling too. A History page past the
 * oldest opens the oldest, and a re-reading of a threshold not crossed opens the newest History
 * spread. Once the run has ended, every route but History and its re-readings opens the run end,
 * Settings among them.
 */
export function resolve(
  asked: Asked | null,
  run: RunView,
  lastStep: EpisodeRoute,
): Route {
  if (asked?.kind === 'history') {
    return { kind: 'history', page: Math.min(asked.page, historySpreadCount(run.history.length)) }
  }
  if (asked?.kind === 'past') return asked.crossing <= run.history.length ? asked : NEWEST_HISTORY
  if (run.phase === 'ended') return END
  const telling = run.phase === 'telling'
  const fallback = telling ? lastStep : onward(run)
  if (asked === null) return fallback
  switch (asked.kind) {
    case 'step':
    case 'told':
      return telling ? asked : fallback
    case 'challenge':
      return telling ? lastStep : CHALLENGE
    case 'end':
      return fallback
    case 'rest':
      return restOpen(run) ? asked : fallback
    case 'crew':
      return crewMember(run, asked.id) ?? fallback
    case 'items':
    case 'rites':
    case 'settings':
      return asked
  }
}

/** The Crew route for member `id` of the crew, walking or not, else for the first walking member
 * in camp-line order; null when no one walks. */
function crewMember(run: RunView, id: string | null): Route | null {
  const shown = run.crew.find((member) => member.member === id) ?? walking(run).at(0)
  return shown === undefined ? null : { kind: 'crew', id: shown.member }
}

/** A re-reading's place within its History spread's: its steps in order, then its told page,
 * all before the next newer spread. */
function pastOffset(part: EpisodeRoute): number {
  return (part.kind === 'step' ? part.n : STEPS + 1) / (STEPS + 2)
}

/** A route's place in the book's order: History (older spreads first, each followed by the
 * re-readings of its crossings), the resting place, Challenge, the steps, the told page, Crew (one
 * place, whichever member is shown), Items, Rites, Settings, and the run end last.
 * `historyLength` is the crossings made. */
export function rank(route: Route, historyLength: number): number {
  switch (route.kind) {
    case 'history':
      return -1 - route.page
    case 'past':
      return -1 - historyPageOf(route.crossing, historyLength) + pastOffset(route.part)
    case 'rest':
      return -1
    case 'challenge':
      return 0
    case 'step':
      return route.n
    case 'told':
      return STEPS + 1
    case 'crew':
      return STEPS + 2
    case 'items':
      return STEPS + 3
    case 'rites':
      return STEPS + 4
    case 'settings':
      return STEPS + 5
    case 'end':
      return STEPS + 6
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
    case 'crew':
      return 'crew'
    case 'rest':
    case 'items':
    case 'rites':
    case 'settings':
    case 'end':
      return route.kind
  }
}

/** The tabs on show, in the book's order: on the road History, the resting place while its visit
 * is open, Challenge, Crew, Items, Rites & Customs, and Settings; once the run has ended, History
 * and the run end, whose Set out again begins anew. */
export function tabsFor(run: RunView): Tab[] {
  if (run.phase === 'ended') return ['history', 'end']
  const rest: Tab[] = restOpen(run) ? ['rest'] : []
  return ['history', ...rest, 'challenge', 'crew', 'items', 'rites', 'settings']
}

/** The History spread a re-reading turns back to, which holds its crossing. */
export function historyOf(route: PastRoute, historyLength: number): Route {
  return { kind: 'history', page: historyPageOf(route.crossing, historyLength) }
}

/** The spreads the road going on from a told page opens (`onward`), or Set out again does. */
const ROAD_ON: ReadonlySet<Route['kind']> = new Set(['challenge', 'rest', 'end'])

/** Which way the book turns from one spread to another: 1 forward, -1 back. From the live
 * telling's spreads (a step or the told page, not a re-reading's) to where the road goes on,
 * Challenge, the resting place or the run end, the book turns forward, as the road going on is
 * the story's next page (ADR-0027), though they rank before it: The road goes on from the told
 * page, and Set out again from the step whose foot holds it after an untold threshold. During a
 * telling Challenge opens the step itself (`resolve`), so a live step leaves for Challenge only
 * as the road goes on. Every other turn follows the book's order (`rank`), so the told page still
 * turns back to History. */
export function direction(from: Route, to: Route, run: RunView): 1 | -1 {
  if (isEpisode(from) && ROAD_ON.has(to.kind)) return 1
  const length = run.history.length
  return rank(to, length) >= rank(from, length) ? 1 : -1
}

/** The spread a route draws on, as the book's page-turn key: one for every crew member's route,
 * so choosing another member redraws the Crew spread in place rather than turning a leaf
 * (ADR-0027); every other route's own hash. */
export function spreadKey(route: Route): string {
  return route.kind === 'crew' ? '#crew' : toHash(route)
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
 * The open route: what the hash asks for as `open` resolves it, or null where the book is not
 * open (`open` returns null). When the resolved route differs from the hash, the hash is
 * rewritten in place. `navigate` opens a route as a new history entry.
 */
export function useRoute(open: (asked: Asked | null) => Route | null): {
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
