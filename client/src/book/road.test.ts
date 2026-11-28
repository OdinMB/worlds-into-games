import { describe, expect, it } from 'vitest'

import { member, runView } from '../testing/fixtures'
import { roadStops, type RoadStop } from './road'

const at = (position: number) =>
  roadStops(runView([member('halima')], { position, history: [] }))
const kinds = (stops: RoadStop[]) => stops.map((stop) => stop.kind)
/** Each well's tent in road order, crossed, next and ahead. */
const tents = (stops: RoadStop[]) => stops.flatMap((stop) => ('tent' in stop ? [stop.tent] : []))

describe('roadStops', () => {
  it('starts at the first camp with the whole road ahead', () => {
    expect(kinds(at(0))).toEqual([
      'here', 'next', 'ahead', 'ahead', 'ahead', 'ahead', 'ahead', 'ahead', 'ahead', 'city',
    ])
  })

  it('puts the thresholds crossed behind the camp and the rest ahead of the next', () => {
    expect(kinds(at(4))).toEqual([
      'past', 'past', 'past', 'past', 'here', 'next', 'ahead', 'ahead', 'ahead', 'city',
    ])
    expect(kinds(at(7))).toEqual([
      'past', 'past', 'past', 'past', 'past', 'past', 'past', 'here', 'next', 'city',
    ])
  })

  it('runs from left to right across the spread', () => {
    for (const position of [0, 4, 7]) {
      const xs = at(position).map((stop) => stop.x)
      expect(xs.every((x, i) => i === 0 || x > xs[i - 1])).toBe(true)
      expect(Math.min(...xs)).toBeGreaterThan(0)
      expect(Math.max(...xs)).toBeLessThan(100)
    }
  })

  it('pitches a tent at each well a resting place follows, unnamed ahead', () => {
    const unnamed = { name: null }
    expect(tents(at(0))).toEqual([null, null, unnamed, null, null, unnamed, null, null])
    const one = roadStops(runView([member('halima')], { rests: [{ index: 2, name: null }] }))
    expect(tents(one)).toEqual([null, unnamed, null, null, null, null, null, null])
  })

  it('names a resting place on its tent once the caravan reached it', () => {
    const reached = roadStops(
      runView([member('halima')], {
        position: 4,
        rests: [
          { index: 3, name: 'The Salt Market' },
          { index: 6, name: null },
        ],
      }),
    )
    expect(tents(reached)).toEqual([null, null, { name: 'The Salt Market' }, null, null, { name: null }, null, null])
  })

  it('names the next threshold and none ahead of it', () => {
    const named = at(4).filter((stop) => 'name' in stop)
    expect(named).toEqual([expect.objectContaining({ kind: 'next', name: 'The Well of Seven Ropes' })])
  })
})
