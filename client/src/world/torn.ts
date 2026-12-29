// Outlines torn by hand, for the paper the stand-ins are cut from (world/cutPaper.tsx). A drawing gives a
// smooth outline of absolute `M`, `L` and `C` steps; torn, it wavers, the same way on every call, since the
// waver is drawn from the outline itself. Each outline is torn once and kept.

import { random } from '../random'

type Point = [number, number]

/** How far apart the points of a torn edge are, and how far they stray, in units of the drawing. */
const TEAR = 24
const STRAY = 7
/** A curve keeps at least this many points, or a small round piece has corners. */
const ROUND = 5
/** One fibre shows on about this much paper, and no sheet has more than `MOST`. */
const PAPER = 9000
const MOST = 26

/** The point at `t` (0 to 1) of a line or a curve through its pulls, by halving it down. */
function between(curve: Point[], t: number): Point {
  if (curve.length === 1) return curve[0]
  const nearer = curve.slice(1).map(([x, y], i): Point => {
    const [fromX, fromY] = curve[i]
    return [fromX + (x - fromX) * t, fromY + (y - fromY) * t]
  })
  return between(nearer, t)
}

/** The points along an outline, its corners kept. */
function along(d: string): Point[] {
  const points: Point[] = []
  let from: Point = [0, 0]
  for (const [, step, rest] of d.matchAll(/([MLC])([^MLCZ]*)/g)) {
    const numbers = (rest.match(/-?[\d.]+/g) ?? []).map(Number)
    const pulls = Array.from({ length: numbers.length / 2 }, (_, i): Point => [numbers[2 * i], numbers[2 * i + 1]])
    const to = pulls[pulls.length - 1]
    if (step !== 'M') {
      const curve = [from, ...pulls]
      const reach = pulls.reduce((sum, [x, y], i) => sum + Math.hypot(x - curve[i][0], y - curve[i][1]), 0)
      const count = Math.max(step === 'C' ? ROUND : 1, Math.round(reach / TEAR))
      for (let i = 1; i < count; i++) points.push(between(curve, i / count))
    }
    points.push(to)
    from = to
  }
  return points
}

/** A seed for `random`, always the same one for the same words. */
function seedOf(words: string): number {
  let seed = 7
  for (const letter of words) seed = (seed * 31 + letter.charCodeAt(0)) % 2147483647 || 7
  return seed
}

/** `make` for each outline once. */
function kept(make: (d: string) => string): (d: string) => string {
  const made = new Map<string, string>()
  return (d) => {
    const known = made.get(d) ?? make(d)
    made.set(d, known)
    return known
  }
}

/** The outline as if torn by hand, closed. */
export const tear = kept((d) => {
  const next = random(seedOf(d))
  const stray = (at: number) => Math.round(at + (next() - 0.5) * STRAY)
  const points = along(d).map(([x, y]): Point => [stray(x), stray(y)])
  // each point from the one before it, which writes half as much as its place would
  const steps = points.map(([x, y], i) => (i === 0 ? `M${x} ${y}` : `l${x - points[i - 1][0]} ${y - points[i - 1][1]}`))
  return `${steps.join('')}Z`
})

/** Whether a point lies inside an outline: a line from it to the right crosses the edge an odd number of
 * times. */
function inside([x, y]: Point, outline: Point[]): boolean {
  return outline.reduce((odd, [toX, toY], i) => {
    const [fromX, fromY] = outline.at(i - 1)!
    const crosses = fromY > y !== toY > y && x < ((toX - fromX) * (y - fromY)) / (toY - fromY) + fromX
    return crosses ? !odd : odd
  }, false)
}

/** The short fibres that show on a sheet of this outline, all inside it. */
export const fibres = kept((d) => {
  const outline = along(d)
  const next = random(seedOf(`${d} fibres`))
  const [xs, ys] = [outline.map(([x]) => x), outline.map(([, y]) => y)]
  const [left, top] = [Math.min(...xs), Math.min(...ys)]
  const [width, height] = [Math.max(...xs) - left, Math.max(...ys) - top]
  const hairs: string[] = []
  for (let i = 0; i < Math.min(MOST, (width * height) / PAPER); i++) {
    const from: Point = [Math.round(left + next() * width), Math.round(top + next() * height)]
    const step: Point = [Math.round(10 + next() * 24), Math.round((next() - 0.5) * 16)]
    const to: Point = [from[0] + step[0], from[1] + step[1]]
    if (inside(from, outline) && inside(to, outline)) hairs.push(`M${from[0]} ${from[1]}l${step[0]} ${step[1]}`)
  }
  return hairs.join('')
})
