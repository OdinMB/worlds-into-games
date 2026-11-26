import { describe, expect, it } from 'vitest'

import { entry } from '../testing/fixtures'
import { historyPages } from './pages'

const names = (spread: ReturnType<typeof historyPages>[number]) => [
  spread.left.name,
  spread.right?.name ?? null,
]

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
