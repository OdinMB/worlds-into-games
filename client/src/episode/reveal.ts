// The reader's place in a telling. A telling is read as one sequence of parts: for each step its
// beats, then its ending (the consequence, or the quiet slip when it has none). The reader's place
// is how many of those parts they have read, whether a page's first beat is owed, and the leaf open
// on each step. A beat counts as arrived only once it has a place on its page (`pack`), so nothing
// is shown before its place is known. A tap shows only what has arrived: while the next part has
// not, a tap does nothing and the foot says the teller goes on. A page never opens empty, so an
// owed first beat (the telling's, or a newly opened step's) appears on its own once placed. An
// untold telling stops the gating, so everything placed shows; a re-reading, or the all-at-once
// pace, has read everything, so every placed part shows and only its leaves and steps move, each
// on a tap. Pure; a hook holds the reader and turns the page when a tap's move is a turn, and the
// pages draw the snapshot `viewOf` makes of the step on show.

import type { EpisodeRoute } from '../book/route'
import { leavesOf, type Slot } from './pack'
import type { Playback, Step } from './playback'
import { readOn } from './reading'

/** Where a reader is in a telling. */
export interface Reader {
  /** Parts of the telling read so far, in its order: each step's beats, then its ending.
   * Infinity for a re-reading, or the all-at-once pace, which shows everything placed. */
  read: number
  /** Whether a page's first beat is owed, to appear on its own once placed: set where a telling
   * starts or a step opens before its first beat is placed, never by a tap. */
  owed: boolean
  /** The leaf open on each step, by the step's turn; a step not listed is on leaf 1. */
  leaves: Readonly<Record<number, number>>
}

/** A live telling's reader at its start: nothing read, and its first beat owed, so it appears on
 * its own once the wait is left and it is placed. */
export const initialReader: Reader = { read: 0, owed: true, leaves: {} }

/** A re-reading's reader: everything shown, nothing owed, every step on its first leaf. */
export const wholeReader: Reader = { read: Infinity, owed: false, leaves: {} }

/** What a reader works from: the telling as built so far, and the slots of each step's placed
 * beats, by turn. */
export interface Telling {
  playback: Playback
  slots: Readonly<Record<number, readonly Slot[]>>
}

/** What a tap on a step does next. */
export type Move =
  /** Show the next part on the open leaf. */
  | { kind: 'reveal' }
  /** Turn to a later leaf of this step, showing the next part there when `reveals`. */
  | { kind: 'leaf'; leaf: number; reveals: boolean }
  /** Turn to the next step or the told page. */
  | { kind: 'turn'; to: EpisodeRoute }
  /** Nothing to show yet: a tap does nothing. */
  | { kind: 'wait' }
  | { kind: 'none' }

/** What changes the reader's place, each on the step on show. */
export type ReaderAction =
  /** A tap, a click, Space or Enter. */
  | { type: 'advance'; at: Telling; step: number }
  /** The playback grew or a beat was measured. */
  | { type: 'arrive'; at: Telling; step: number }
  /** A step opened: by Read on, a tap, its address or a reload. */
  | { type: 'open-step'; at: Telling; step: number }
  /** Earlier. */
  | { type: 'leaf-back'; at: Telling; step: number }

/** What a step's pages show of it. */
export interface Shown {
  /** How many of the step's beats are shown (each one placed). */
  beats: number
  /** Whether the step's ending is shown. */
  ending: boolean
  /** The leaf open, kept within the leaves the step takes. */
  leaf: number
  /** The leaves the step's placed beats take, at least 1. */
  leaves: number
}

/** What the right page's foot offers: Go on, the teller going on (the ticket disabled), Read on,
 * or nothing. */
export type Cue = 'go-on' | 'loading' | 'read-on' | null

function stepOf(playback: Playback, n: number): Step | undefined {
  return playback.steps.find((step) => step.turn === n)
}

/** The parts of the steps before step `n`: each one's beats and its ending. */
function partsBefore(playback: Playback, n: number): number {
  return playback.steps
    .filter((step) => step.turn < n)
    .reduce((parts, step) => parts + step.beats.length + 1, 0)
}

/** The slots of the step's beats placed so far, in reading order. */
function placedSlots(at: Telling, step: Step): readonly Slot[] {
  return (at.slots[step.turn] ?? []).slice(0, step.beats.length)
}

/** Whether the step's ending may show once read to: the step has ended and every beat is placed. */
function endable(step: Step, placed: number): boolean {
  return step.ended && placed === step.beats.length
}

/** Whether the reader has read everything: a re-reading, or the all-at-once pace. */
function readsWhole(state: Reader): boolean {
  return state.read === Infinity
}

/** Whether what shows waits on the reader's taps: not for a re-reading or the all-at-once pace,
 * nor once untold. */
function gated(state: Reader, playback: Playback): boolean {
  return playback.status !== 'untold' && !readsWhole(state)
}

/** What step `n`'s pages show, from the reader's place and the beats placed so far. */
export function shownOf(state: Reader, at: Telling, n: number): Shown {
  const step = stepOf(at.playback, n)
  if (step === undefined) return { beats: 0, ending: false, leaf: 1, leaves: 1 }
  const slots = placedSlots(at, step)
  const leaves = leavesOf(slots)
  const leaf = Math.min(Math.max(state.leaves[n] ?? 1, 1), leaves)
  const local = gated(state, at.playback) ? state.read - partsBefore(at.playback, n) : Infinity
  const beats = Math.min(Math.max(local, 0), slots.length)
  const ending = endable(step, slots.length) && local > step.beats.length
  return { beats, ending, leaf, leaves }
}

/** What a tap shows next of a step not yet read whole: its next beat once placed, turning to the
 * later leaf it lands on; then its ending, once the step has ended with every beat placed. */
function unread(step: Step, slots: readonly Slot[], shown: Shown): Move {
  if (shown.beats < step.beats.length) {
    const next = slots.at(shown.beats)
    if (next === undefined) return { kind: 'wait' }
    return next.leaf > shown.leaf ? { kind: 'leaf', leaf: next.leaf, reveals: true } : { kind: 'reveal' }
  }
  return endable(step, slots.length) ? { kind: 'reveal' } : { kind: 'wait' }
}

/** What a tap on step `n` does next: forward over leaves already shown (after Earlier, and every
 * leaf of a step shown whole), the step's next part, then a turn to where Read on leads, waiting
 * while there is nowhere yet. */
export function nextMove(state: Reader, at: Telling, n: number): Move {
  const step = stepOf(at.playback, n)
  if (step === undefined) return at.playback.status === 'untold' ? { kind: 'none' } : { kind: 'wait' }
  const shown = shownOf(state, at, n)
  const slots = placedSlots(at, step)
  const lastShownLeaf = shown.beats > 0 ? slots[shown.beats - 1].leaf : 1
  if (shown.leaf < lastShownLeaf) return { kind: 'leaf', leaf: shown.leaf + 1, reveals: false }
  if (gated(state, at.playback) && !shown.ending) return unread(step, slots, shown)
  // Read whole, an ended step still turns only once its ending may show: its last beat placed.
  if (readsWhole(state) && at.playback.status !== 'untold' && step.ended && !shown.ending) return { kind: 'wait' }
  const to = readOn(at.playback, n)
  return to === null ? { kind: 'wait' } : { kind: 'turn', to }
}

function withLeaf(
  leaves: Reader['leaves'],
  n: number,
  leaf: number,
): Reader['leaves'] {
  return (leaves[n] ?? 1) === leaf ? leaves : { ...leaves, [n]: leaf }
}

/** The reader after a tap, or after the arrival an owed first beat waits for: the next part shown,
 * or the later leaf it lands on turned to; unchanged while there is nothing to show yet. The hook
 * turns the page on a turn; the reader only stops owing. */
function settle(state: Reader, at: Telling, n: number): Reader {
  const move = nextMove(state, at, n)
  switch (move.kind) {
    case 'wait':
      return state
    case 'reveal':
      return { ...state, read: state.read + 1, owed: false }
    case 'leaf':
      return {
        read: move.reveals ? state.read + 1 : state.read,
        owed: false,
        leaves: withLeaf(state.leaves, n, move.leaf),
      }
    case 'turn':
    case 'none':
      return { ...state, owed: false }
  }
}

/** Step `n` opened: the steps before it read whole and, as a page never opens empty, its first
 * beat with it, or owed until placed. A step whose first beat was shown keeps the reader's place. */
function opened(state: Reader, at: Telling, n: number): Reader {
  const before = partsBefore(at.playback, n)
  // A re-reading, or the all-at-once pace, has read everything, so it passes here too.
  if (state.read > before) return { ...state, owed: false }
  const step = stepOf(at.playback, n)
  const placed = step === undefined ? 0 : placedSlots(at, step).length
  if (placed > 0) return { ...state, read: before + 1, owed: false }
  return { ...state, read: before, owed: true }
}

/** Earlier: back one leaf of step `n`, never before the first. */
function leafBack(state: Reader, at: Telling, n: number): Reader {
  const leaf = Math.max(1, shownOf(state, at, n).leaf - 1)
  return { ...state, leaves: withLeaf(state.leaves, n, leaf), owed: false }
}

function changed(state: Reader, action: ReaderAction): Reader {
  const { at, step } = action
  switch (action.type) {
    case 'advance':
      return settle(state, at, step)
    case 'arrive':
      return state.owed ? settle(state, at, step) : state
    case 'open-step':
      return opened(state, at, step)
    case 'leaf-back':
      return leafBack(state, at, step)
  }
}

/** The reader after an action; the very same object when the action changes nothing, so the hook
 * holding it sees no change. */
export function reader(state: Reader, action: ReaderAction): Reader {
  const after = changed(state, action)
  const same = after.read === state.read && after.owed === state.owed && after.leaves === state.leaves
  return same ? state : after
}

/** The all-at-once pace: the reader made whole, as a re-reading is, on the leaf it has open. Every
 * placed beat then shows as it is placed, and each step's ending once it may; its later leaves and
 * the next step still turn only on a tap. The very same object when the reader is whole already,
 * so the hook holding it sees no change. */
export function allAtOnce(state: Reader): Reader {
  return readsWhole(state) && !state.owed ? state : { ...state, read: Infinity, owed: false }
}

/** What the right page's foot offers on step `n`: Go on where a tap shows or turns within the step,
 * the teller going on (the ticket disabled) while there is nothing to show yet, Read on where a tap
 * turns the page, and nothing on a step an untold telling never opened. */
export function cueOf(state: Reader, at: Telling, n: number): Cue {
  const move = nextMove(state, at, n)
  switch (move.kind) {
    case 'reveal':
    case 'leaf':
      return 'go-on'
    case 'wait':
      return 'loading'
    case 'turn':
      return 'read-on'
    case 'none':
      return null
  }
}

/** Which way the book turns between two frames of one route: forward (true) to a higher leaf,
 * back (false) to a lower one; null for the same leaf or two routes, where the book's order
 * decides. */
export function leafTurn(
  from: { key: string; leaf: number },
  to: { key: string; leaf: number },
): boolean | null {
  if (from.key !== to.key || from.leaf === to.leaf) return null
  return to.leaf > from.leaf
}

/** The step on show as its pages draw it: the slots of its shown beats, whether its ending is
 * shown, the leaf open and the leaves the step takes, and what its foot offers. It travels in the
 * page turn's frame (ADR-0041). */
export interface ReaderView {
  step: number
  slots: readonly Slot[]
  ending: boolean
  leaf: number
  leaves: number
  cue: Cue
  /** Whether the pages are still the wait's, whatever of the telling has arrived. */
  waits: boolean
}

/** Whether the step's ending lies open: shown, and on the leaf that holds it, the step's last
 * (ADR-0044). Its card is drawn, and its sound heard, only then. */
export function endingOpen(view: ReaderView): boolean {
  return view.ending && view.leaf === view.leaves
}

/** Step `n` as the reader shows it. */
export function viewOf(state: Reader, at: Telling, n: number): ReaderView {
  const shown = shownOf(state, at, n)
  return {
    step: n,
    slots: (at.slots[n] ?? []).slice(0, shown.beats),
    ending: shown.ending,
    leaf: shown.leaf,
    leaves: shown.leaves,
    cue: cueOf(state, at, n),
    waits: false,
  }
}

/** The wait before a live telling's first step (ADR-0072): it shows nothing of the telling, and offers
 * Go on once there is something behind it, the first beat or that the telling came to nothing. */
export function waitView(playback: Playback): ReaderView {
  const ready = playback.status === 'untold' || (stepOf(playback, 1)?.beats.length ?? 0) > 0
  return { step: 1, slots: [], ending: false, leaf: 1, leaves: 1, cue: ready ? 'go-on' : 'loading', waits: true }
}

/** Whether two snapshots draw the same pages, whatever their identity: the frame keeps its value
 * while they do, so a page turn's value is not rebuilt on every render. */
export function sameView(a: ReaderView | null, b: ReaderView | null): boolean {
  if (a === null || b === null) return a === b
  return (
    a.step === b.step &&
    a.ending === b.ending &&
    a.leaf === b.leaf &&
    a.leaves === b.leaves &&
    a.cue === b.cue &&
    a.waits === b.waits &&
    a.slots.length === b.slots.length &&
    a.slots.every((slot, i) => slot.leaf === b.slots[i].leaf && slot.side === b.slots[i].side)
  )
}
