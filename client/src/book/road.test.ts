import { describe, expect, it } from 'vitest'

import { member, runView } from '../testing/fixtures'
import { roadStops, type RoadStop } from './road'

const at = (position: number) =>
  roadStops(runView([member('halima')], { position, history: [] }))
const kinds = (stops: RoadStop[]) => stops.map((stop) => stop.kind)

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

  it('pitches a tent at each well where the caravan camps at a settlement', () => {
    const wells = at(0).filter((stop) => stop.kind !== 'city' && stop.kind !== 'here')
    expect(wells.map((stop) => 'settlement' in stop && stop.settlement)).toEqual([
      false, false, true, false, false, true, false, false,
    ])
    const settled = roadStops(runView([member('halima')], { position: 0, settlements: [2] }))
    expect(settled.filter((stop) => 'settlement' in stop && stop.settlement)).toHaveLength(1)
  })

  it('names the next threshold and none ahead of it', () => {
    const named = at(4).filter((stop) => 'name' in stop)
    expect(named).toEqual([expect.objectContaining({ kind: 'next', name: 'The Well of Seven Ropes' })])
  })
})
