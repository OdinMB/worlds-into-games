import { describe, expect, it } from 'vitest'

import { entry } from '../testing/fixtures'
import { historyPageOf, historyPages, historySpreadCount } from './pages'

const names = (spread: ReturnType<typeof historyPages>[number]) => [
  spread.left.name,
  spread.right?.name ?? null,
]

const crossings = (count: number) => Array.from({ length: count }, (_, index) => entry(index))

describe('historyPages', () => {
  it('lays the crossed thresholds out two to a spread, newest first', () => {
    const spreads = historyPages([entry(0), entry(1), entry(2), entry(3)])
    expect(spreads.map(names)).toEqual([
      ['Threshold 3', 'Threshold 2'],
      ['Threshold 1', 'Threshold 0'],
    ])
  })

  it('leaves the last right page empty for an odd count', () => {
    const spreads = historyPages([entry(0), entry(1), entry(2)])
    expect(spreads.map(names)).toEqual([
      ['Threshold 2', 'Threshold 1'],
      ['Threshold 0', null],
    ])
    expect(historyPages([])).toEqual([])
  })
})

describe('historyPageOf', () => {
  it('finds the spread holding a crossing, counted from 1: the newest, an odd last, the oldest', () => {
    expect(historyPageOf(5, 5)).toBe(1)
    expect(historyPageOf(4, 5)).toBe(1)
    expect(historyPageOf(2, 5)).toBe(2)
    // the oldest of an odd count stands alone on the last spread, of an even one on its right
    expect(historyPageOf(1, 5)).toBe(3)
    expect(historyPageOf(1, 4)).toBe(2)
  })

  it('agrees with the spreads historyPages lays out', () => {
    for (let count = 1; count <= 9; count += 1) {
      const spreads = historyPages(crossings(count))
      expect(historySpreadCount(count)).toBe(spreads.length)
      for (let crossing = 1; crossing <= count; crossing += 1) {
        const spread = spreads[historyPageOf(crossing, count) - 1]
        expect([spread.left.index, spread.right?.index]).toContain(crossing - 1)
      }
    }
  })

  it('counts one placard spread before any crossing', () => {
    expect(historySpreadCount(0)).toBe(1)
  })
})
