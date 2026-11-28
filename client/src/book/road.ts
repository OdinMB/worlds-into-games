// The road as the player may know it, for the band across the History spread: one well per
// threshold (crossed ones behind the camp, the rest ahead of the next), the camp's fire, the next
// threshold by name, a tent at each well a resting place follows, named once the caravan reached
// it, and the city at the end. Thresholds after the next go unnamed here (ADR-0021; what recon
// learned of them is the Resting place spread's); crossed ones are named in the History.
// Each stop's `x` is its place across the whole spread, in per cent; the camp and the next
// threshold sit on the left page as the style kit draws them, the wells ahead spread over both
// pages, clear of the gutter.

import type { RunView } from '../api/types'

/** The tent pitched at a well a resting place follows: the place's name once the caravan reached
 * it, null for one ahead. */
export interface Tent {
  name: string | null
}

export type RoadStop =
  | { kind: 'past'; x: number; tent: Tent | null }
  | { kind: 'here'; x: number }
  | { kind: 'next'; x: number; name: string; tent: Tent | null }
  | { kind: 'ahead'; x: number; tent: Tent | null }
  | { kind: 'city'; x: number }

const HERE_X = 21
const NEXT_X = 30
const CITY_X = 95
/** The wells behind the camp share this stretch, at most this far apart. */
const BEHIND = { from: 3, to: 14, gap: 3.75 }
/** The wells ahead share the rest of the left page and the right page, leaving the gutter. */
const AHEAD = { left: [38, 45], right: [55, 89] } as const

function behindX(i: number, count: number): number {
  const gap = count > 1 ? Math.min(BEHIND.gap, (BEHIND.to - BEHIND.from) / (count - 1)) : 0
  return BEHIND.from + i * gap
}

function aheadX(i: number, count: number): number {
  const leftSpan = AHEAD.left[1] - AHEAD.left[0]
  const span = leftSpan + (AHEAD.right[1] - AHEAD.right[0])
  const u = ((i + 0.5) * span) / count
  return u <= leftSpan ? AHEAD.left[0] + u : AHEAD.right[0] + (u - leftSpan)
}

export function roadStops(run: RunView): RoadStop[] {
  // A resting place stands before the threshold it is indexed by, so its tent is at the well
  // crossed before it.
  const tentAfter = (threshold: number): Tent | null => {
    const rest = run.rests.find((mark) => mark.index === threshold + 1)
    return rest === undefined ? null : { name: rest.name }
  }
  const stops: RoadStop[] = []
  for (let i = 0; i < run.position; i++) {
    stops.push({ kind: 'past', x: behindX(i, run.position), tent: tentAfter(i) })
  }
  stops.push({ kind: 'here', x: HERE_X })
  if (run.next !== null && run.position < run.road_length) {
    stops.push({
      kind: 'next',
      x: NEXT_X,
      name: run.next.challenge.name,
      tent: tentAfter(run.position),
    })
  }
  const ahead = Math.max(0, run.road_length - run.position - 1)
  for (let k = 0; k < ahead; k++) {
    stops.push({ kind: 'ahead', x: aheadX(k, ahead), tent: tentAfter(run.position + 1 + k) })
  }
  stops.push({ kind: 'city', x: CITY_X })
  return stops
}
