// What the step pages measured, kept above the page turn for each episode (ADR-0042), and the
// room and packing that follow from it. A live left page reports every arrived beat's height and
// its column's height on the leaf it draws, with the swing to the other kind of leaf (a
// continuation leaf trades the title cartouche for a foot); a live right page reports its room
// above the stage. Each kind of leaf's own measure is kept over one inferred from the other, so
// whichever leaf is on show cannot change the room of the other once that one was measured: a
// page that differs from the probe's copy (step 1's *begins again* line after a retold telling)
// never moves a beat already shown. A step whose columns are not measured yet borrows the last
// room measured, so the incoming page of a turn packs its first beat before it is live; its later
// beats count as unplaced until its own room is measured, so none moves leaf as the page lands.

import { pack, type Room, type Slot } from './pack'
import type { Playback } from './playback'

/** What a live page measures, in px as laid out: on the left, its leaf, its column's height
 * there, the swing to the other kind of leaf, the gap between beats and each arrived beat's height
 * by step; on the right, the room its column has for beats, above the stage. */
export type PageMeasures =
  | {
      side: 'l'
      leaf: number
      column: number
      swing: number
      gap: number
      beats: Readonly<Record<number, readonly number[]>>
    }
  | { side: 'r'; room: number }

/** A step's left column as measured on each kind of leaf, and the swing between them. */
interface LeftColumn {
  first: number | null
  next: number | null
  swing: number
  gap: number
}

/** One episode's measures: its beats' heights by step, and each step's columns. */
interface Measured {
  heights: Readonly<Record<number, readonly number[]>>
  left: Readonly<Record<number, LeftColumn>>
  right: Readonly<Record<number, number>>
}

/** Every episode's measures, by key (`live`, `past-<crossing>`), and the last room measured. */
export interface Measures {
  episodes: Readonly<Record<string, Measured>>
  last: Room | null
}

export const NO_MEASURES: Measures = { episodes: {}, last: null }

const NOTHING_MEASURED: Measured = { heights: {}, left: {}, right: {} }

/** Whole pixels, rounded down, a hair of float error kept from costing one. */
function whole(px: number): number {
  return Math.floor(px + 0.001)
}

function sameNumbers(a: readonly number[] | undefined, b: readonly number[]): boolean {
  return a !== undefined && a.length === b.length && a.every((n, i) => n === b[i])
}

function sameRoom(a: Room | null, b: Room | null): boolean {
  if (a === null || b === null) return a === b
  return a.first === b.first && a.next === b.next && a.right === b.right && a.gap === b.gap
}

/** A step's own room, once both its columns are measured: each kind of leaf's left column as
 * measured, or inferred from the other kind by the swing. */
function ownRoom(measured: Measured, step: number): Room | null {
  const left = measured.left[step]
  const right = measured.right[step]
  if (left === undefined || right === undefined) return null
  const first = left.first ?? (left.next === null ? null : left.next - left.swing)
  const next = left.next ?? (left.first === null ? null : left.first + left.swing)
  if (first === null || next === null) return null
  return { first: whole(first), next: whole(next), right: whole(right), gap: left.gap }
}

function withPage(was: Measured, step: number, page: PageMeasures): Measured {
  if (page.side === 'r') {
    return was.right[step] === page.room ? was : { ...was, right: { ...was.right, [step]: page.room } }
  }
  let now = was
  const old = was.left[step] ?? { first: null, next: null, swing: page.swing, gap: page.gap }
  const left: LeftColumn =
    page.leaf === 1
      ? { ...old, first: page.column, swing: page.swing, gap: page.gap }
      : { ...old, next: page.column, swing: page.swing, gap: page.gap }
  if (
    was.left[step] === undefined ||
    left.first !== old.first ||
    left.next !== old.next ||
    left.swing !== old.swing ||
    left.gap !== old.gap
  ) {
    now = { ...now, left: { ...now.left, [step]: left } }
  }
  const grown = Object.entries(page.beats).filter(
    ([turn, heights]) => !sameNumbers(now.heights[Number(turn)], heights),
  )
  if (grown.length > 0) now = { ...now, heights: { ...now.heights, ...Object.fromEntries(grown) } }
  return now
}

/** The store with a page's measures of `step` in `episode` taken in; the very same store where
 * they change nothing. */
export function measured(store: Measures, episode: string, step: number, page: PageMeasures): Measures {
  const was = store.episodes[episode] ?? NOTHING_MEASURED
  const now = withPage(was, step, page)
  if (now === was) return store
  const room = ownRoom(now, step)
  return {
    episodes: { ...store.episodes, [episode]: now },
    last: room === null || sameRoom(room, store.last) ? store.last : room,
  }
}

/** The room step `step` of `episode` has: its own once measured, else the last room measured. */
export function roomOf(store: Measures, episode: string, step: number): Room | null {
  return ownRoom(store.episodes[episode] ?? NOTHING_MEASURED, step) ?? store.last
}

/** Each step's measured beats packed onto its leaves (episode/pack.ts), by turn. On borrowed room
 * only a step's first beat counts as placed, so the incoming page of a turn opens with it; the rest
 * wait for the step's own room, since a title that wraps differently would move a beat placed on
 * the borrowed one to another leaf as the page lands. */
export function packed(store: Measures, episode: string, playback: Playback): Record<number, Slot[]> {
  const measured = store.episodes[episode] ?? NOTHING_MEASURED
  const slots: Record<number, Slot[]> = {}
  for (const step of playback.steps) {
    const own = ownRoom(measured, step.turn)
    const placed = pack(measured.heights[step.turn] ?? [], own ?? store.last)
    slots[step.turn] = own === null ? placed.slice(0, 1) : placed
  }
  return slots
}

/** The store without an episode's measures (a retold telling's, or the last threshold's); the last
 * room stays for the next. */
export function forgotten(store: Measures, episode: string): Measures {
  if (!Object.hasOwn(store.episodes, episode)) return store
  return { ...store, episodes: Object.fromEntries(Object.entries(store.episodes).filter(([key]) => key !== episode)) }
}
