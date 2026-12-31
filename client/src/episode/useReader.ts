// The reader's place in the book's tellings, held above the page turn (ADR-0041): the live
// telling's reader (episode/reveal.ts) and each re-read crossing's leaves, with the measures the
// step pages took (episode/measures.ts, ADR-0042), from which each step's beats are packed onto its
// leaves. A live telling starts on the wait, which stays, whatever arrives, until the player goes on
// (ADR-0072). As the book turns to a step it opens it; an owed first beat shows once it arrives; a tap
// past a step's end turns the book as Read on would; Space, Enter and a click on the pages go on
// (`useGoOn`), and do nothing while the next part has not arrived. Under the all-at-once pace
// (settings/pace.ts) the live telling is read whole as soon as the wait is left, each part showing as
// it is placed, its leaves and steps still turning only on a tap; going back to one beat at a time
// applies from the next telling, so nothing shown is taken back. The book gets a snapshot of the
// step on show, which travels in the page turn's frame, what its pages may call, and the words its
// live region speaks of each reveal of the live telling (episode/announce.ts). The hash never
// names a leaf: how many a step takes depends on the measured layout.

import { useEffect, useState } from 'react'

import type { Challenge } from '../api/types'
import { isOpen, type BookData } from '../book/bookData'
import { names, type Names } from '../book/names'
import { toHash, type EpisodeRoute, type Route } from '../book/route'
import { usePast, type Past } from '../history/usePast'
import { usePace, type Pace } from '../settings/pace'
import { useGoOn } from './advanceInput'
import { announcement, newlyShown, READY, type Heard } from './announce'
import { sameTelling, tellingOf, type LiveTelling } from './liveTelling'
import { forgotten, measured, NO_MEASURES, packed, type Measures, type PageMeasures } from './measures'
import type { Playback } from './playback'
import {
  allAtOnce,
  initialReader,
  nextMove,
  reader,
  sameView,
  viewOf,
  waitView,
  wholeReader,
  type Reader,
  type ReaderAction,
  type ReaderView,
  type Telling,
} from './reveal'

/** What the step pages get: the snapshot of the step on show (null on any other spread), and what
 * they call. */
export interface Reading {
  view: ReaderView | null
  advance: () => void
  leafBack: () => void
  measure: (step: number, measures: PageMeasures) => void
}

export interface Held {
  /** The telling the live reader follows. */
  live: LiveTelling
  /** Whether the live telling's wait is left: by the player's press, or by a later step on show. */
  begun: boolean
  /** By episode: `live`, or `past-<crossing>`. */
  readers: Readonly<Record<string, Reader>>
  measures: Measures
  /** The hash of the spread last opened. */
  opened: string
  /** A turn an owed first beat asked for once the telling moved on without it (it went untold);
   * an effect makes it. */
  turn: { to: Route } | null
  view: ReaderView | null
  /** How much of each step of the live telling the live region has spoken, and its last words. */
  heard: Readonly<Record<number, Heard>>
  said: string
}

/** The step spread on show: its episode's key, telling and challenge, the step, and the route of
 * each of the episode's spreads. */
export interface OnShow {
  key: string
  playback: Playback
  challenge: Challenge
  step: number
  route: (part: EpisodeRoute) => Route
}

function onShow(shown: Route, book: BookData, past: Past): OnShow | null {
  if (shown.kind === 'step') {
    if (!isOpen(book.run)) return null
    const route = (part: EpisodeRoute): Route => part
    return { key: 'live', playback: book.playback, challenge: book.run.next.challenge, step: shown.n, route }
  }
  if (shown.kind !== 'past' || shown.part.kind !== 'step' || past.kind !== 'read') return null
  const { crossing } = shown
  return {
    key: `past-${crossing}`,
    playback: past.playback,
    challenge: past.view.challenge,
    step: shown.part.n,
    route: (part) => ({ kind: 'past', crossing, part }),
  }
}

function readerOf(held: Held, key: string): Reader {
  return held.readers[key] ?? (key === 'live' ? initialReader : wholeReader)
}

function withReader(held: Held, key: string, next: Reader): Held {
  return next === readerOf(held, key) ? held : { ...held, readers: { ...held.readers, [key]: next } }
}

function withoutLive(readers: Readonly<Record<string, Reader>>): Readonly<Record<string, Reader>> {
  return Object.fromEntries(Object.entries(readers).filter(([key]) => key !== 'live'))
}

/** `held` with the live region told what the live telling's step on show newly shows. */
function heardIn(held: Held, open: OnShow, view: ReaderView, named: Names): Held {
  const now: Heard = { beats: view.slots.length, ending: view.ending }
  const before = held.heard[open.step]
  if (before !== undefined && before.beats === now.beats && before.ending === now.ending) return held
  const revealed = newlyShown(before, now)
  const step = open.playback.steps.find((s) => s.turn === open.step)
  const said =
    revealed === null || step === undefined ? held.said : announcement(step, revealed, open.challenge, named)
  return { ...held, heard: { ...held.heard, [open.step]: now }, said }
}

/** The reader's state before anything is read. */
export function heldAtStart(live: LiveTelling): Held {
  return {
    live,
    begun: false,
    readers: {},
    measures: NO_MEASURES,
    opened: '',
    turn: null,
    view: null,
    heard: {},
    said: '',
  }
}

/** `held` with the wait on show: its snapshot, and the live region told when the telling is ready. */
function waiting(held: Held, playback: Playback): Held {
  const view = waitView(playback)
  const said = view.cue === 'go-on' ? READY : ''
  if (sameView(view, held.view) && said === held.said) return held
  return { ...held, view, said }
}

/** What a render tells the reader: which live telling it is, the step spread on show (or none),
 * the pace, the open spread's hash and the catalogue's names. */
export interface Render {
  live: LiveTelling
  episode: OnShow | null
  pace: Pace
  hash: string
  named: Names
}

/**
 * Each change a render finds, gathered into one new state in a fixed order: a new telling starts
 * anew, at its wait, on which nothing else is gathered until it is left; the all-at-once pace reads
 * the live telling whole, a step newly opened opens, an owed first
 * beat that has arrived shows (or asks for its turn), the snapshot follows, and the live region
 * hears what it newly shows. The very same `held` where nothing changed. Pure; `useReader` calls it
 * during render, as `useSpread` keeps its frame.
 */
export function gathered(held: Held, render: Render): { held: Held; at: Telling | null } {
  const { live, episode, pace, hash, named } = render
  let h = held
  // A retold telling, or another Set out's, starts its reader, its measures and its words anew.
  if (!sameTelling(h.live, live)) {
    h = {
      ...h,
      live,
      begun: false,
      readers: withoutLive(h.readers),
      measures: forgotten(h.measures, 'live'),
      heard: {},
    }
  }
  const at: Telling | null =
    episode === null
      ? null
      : { playback: episode.playback, slots: packed(h.measures, episode.key, episode.playback) }
  if (episode !== null && episode.key === 'live' && !h.begun) {
    // A later step on show, as after a reload, is past the wait.
    if (episode.step === 1) return { held: waiting(h, episode.playback), at }
    h = { ...h, begun: true }
  }
  // The all-at-once pace reads the live telling whole once it is on show; one beat at a time never
  // gates a reader already whole, so switching back applies from the next telling.
  if (pace === 'all' && episode !== null && episode.key === 'live') {
    h = withReader(h, episode.key, allAtOnce(readerOf(h, episode.key)))
  }
  if (h.opened !== hash) {
    h = { ...h, opened: hash }
    if (episode !== null && at !== null) {
      const opened = reader(readerOf(h, episode.key), { type: 'open-step', at, step: episode.step })
      h = withReader(h, episode.key, opened)
    }
  }
  if (episode !== null && at !== null) {
    const current = readerOf(h, episode.key)
    const move = current.owed ? nextMove(current, at, episode.step) : null
    if (move !== null && move.kind !== 'wait') {
      h = withReader(h, episode.key, reader(current, { type: 'arrive', at, step: episode.step }))
      if (move.kind === 'turn') h = { ...h, turn: { to: episode.route(move.to) } }
    }
  }
  const view = episode !== null && at !== null ? viewOf(readerOf(h, episode.key), at, episode.step) : null
  if (!sameView(view, h.view)) h = { ...h, view }
  if (episode !== null && episode.key === 'live' && h.view !== null) h = heardIn(h, episode, h.view, named)
  return { held: h, at }
}

/**
 * The reader for the book on show, at the spread `shown` draws, and the live region's words. Each
 * change the render finds is gathered into one state update (`gathered`).
 */
export function useReader(
  book: BookData,
  shown: Route,
  navigate: (to: Route) => void,
): { reading: Reading; said: string } {
  const past = usePast(book.run.id, shown.kind === 'past' ? shown.crossing : null)
  const pace = usePace()
  const episode = onShow(shown, book, past)
  const live = tellingOf(book)
  const [held, setHeld] = useState<Held>(() => heldAtStart(live))

  const { held: h, at } = gathered(held, { live, episode, pace, hash: toHash(shown), named: names(book.catalogue) })
  if (h !== held) setHeld(h)

  const key = episode?.key ?? null
  const act = (action: ReaderAction) => {
    if (key !== null) setHeld((prev) => withReader(prev, key, reader(readerOf(prev, key), action)))
  }
  const advance = () => {
    if (episode === null || at === null) return
    if (h.view?.waits) {
      if (h.view.cue === 'go-on') setHeld((prev) => ({ ...prev, begun: true }))
      return
    }
    const move = nextMove(readerOf(h, episode.key), at, episode.step)
    if (move.kind === 'turn') navigate(episode.route(move.to))
    else act({ type: 'advance', at, step: episode.step })
  }
  const leafBack = () => {
    if (episode !== null && at !== null) act({ type: 'leaf-back', at, step: episode.step })
  }
  const measure = (step: number, page: PageMeasures) => {
    if (key === null) return
    setHeld((prev) => {
      const measures = measured(prev.measures, key, step, page)
      return measures === prev.measures ? prev : { ...prev, measures }
    })
  }

  // The turn an owed first beat asked for.
  const { turn } = h
  useEffect(() => {
    if (turn !== null) navigate(turn.to)
  }, [turn, navigate])

  useGoOn(episode !== null, advance)

  return { reading: { view: h.view, advance, leafBack, measure }, said: h.said }
}
