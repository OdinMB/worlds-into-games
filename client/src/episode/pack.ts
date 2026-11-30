// Where a step's beats land on its spread. A step's spread can go on over further leaves, each
// with a left page and a right page under the stage, and each beat takes a place on one of them in
// reading order: in the page it fits, else the next. An empty left page takes any beat, even one
// too tall for it (that page then scrolls); a right page takes only a beat that fits. A beat not
// yet measured stops the packing, so it and every beat after it wait for a place. The packing is
// greedy, so a beat arriving later never moves one placed before it.

/** The room a step's columns have, in px, as the pages measure it. */
export interface Room {
  /** The left column's height on a step's first leaf, in px. */
  first: number
  /** The left column's height on a continuation leaf (leaf 2 on). */
  next: number
  /** The right column's height under the stage, less the room kept for the step's ending. */
  right: number
  /** The gap between two beats in one column. */
  gap: number
}

/** A leaf's left page or its right page. */
export type Side = 'l' | 'r'

/** The page a beat lands on: the step's leaf, counted from 1, and its side. */
export interface Slot {
  leaf: number
  side: Side
}

function capacity(room: Room, at: Slot): number {
  if (at.side === 'r') return room.right
  return at.leaf === 1 ? room.first : room.next
}

function following(at: Slot): Slot {
  return at.side === 'l' ? { leaf: at.leaf, side: 'r' } : { leaf: at.leaf + 1, side: 'l' }
}

/** The height a column holds once it takes the beat, or null where the beat does not fit; `used`
 * is null while the column holds no beat, so the gap is counted only between two beats. */
function taking(room: Room, at: Slot, used: number | null, height: number): number | null {
  if (used === null && at.side === 'l') return height
  const held = used === null ? height : used + room.gap + height
  return held <= capacity(room, at) ? held : null
}

/** The page each beat lands on, in reading order, from the beats' measured heights: a prefix,
 * ending before the first beat not yet measured, and empty without room. */
export function pack(heights: readonly (number | undefined)[], room: Room | null): Slot[] {
  if (room === null) return []
  const slots: Slot[] = []
  let at: Slot = { leaf: 1, side: 'l' }
  let used: number | null = null
  for (const height of heights) {
    if (height === undefined) break
    let held = taking(room, at, used, height)
    while (held === null) {
      at = following(at)
      used = null
      held = taking(room, at, used, height)
    }
    used = held
    slots.push(at)
  }
  return slots
}

/** The leaves the placed beats take: the last one's leaf, at least 1. */
export function leavesOf(slots: readonly Slot[]): number {
  return slots.at(-1)?.leaf ?? 1
}
