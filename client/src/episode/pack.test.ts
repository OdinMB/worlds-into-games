import { describe, expect, it } from 'vitest'

import { leavesOf, pack, type Room, type Slot } from './pack'

const room: Room = { first: 100, next: 120, right: 60, gap: 10 }

function at(leaf: number, side: Slot['side']): Slot {
  return { leaf, side }
}

describe('pack', () => {
  it('fills the left page, then the right, then the next leaf, whose left page has its own room', () => {
    // Leaf 1 left holds 40 + 10 + 40; the 50 moves to its right; the 60 to leaf 2's left, where
    // 60 + 10 + 50 fits the continuation's 120 though it would not fit the first leaf's 100.
    expect(pack([40, 40, 50, 60, 50, 50], room)).toEqual([
      at(1, 'l'),
      at(1, 'l'),
      at(1, 'r'),
      at(2, 'l'),
      at(2, 'l'),
      at(2, 'r'),
    ])
  })

  it('counts the gap only between two beats in one column', () => {
    const even: Room = { first: 100, next: 100, right: 60, gap: 10 }
    expect(pack([45, 45], even)).toEqual([at(1, 'l'), at(1, 'l')])
    expect(pack([45, 46], even)).toEqual([at(1, 'l'), at(1, 'r')])
    // A beat alone in a column needs no gap: the right page's 60 takes a beat of 60.
    expect(pack([100, 60], even)).toEqual([at(1, 'l'), at(1, 'r')])
  })

  it('keeps every beat placed before when another arrives', () => {
    const heights = [30, 70, 20, 55, 90, 10, 130, 40, 60]
    for (let n = 0; n < heights.length; n++) {
      const before = pack(heights.slice(0, n), room)
      const after = pack(heights.slice(0, n + 1), room)
      expect(after.slice(0, n)).toEqual(before)
      expect(after).toHaveLength(n + 1)
    }
  })

  it('gives a beat taller than any column an empty left page of its own', () => {
    expect(pack([300, 20], room)).toEqual([at(1, 'l'), at(1, 'r')])
    // Too tall for leaf 1's right page or the rest of its left, it takes leaf 2's left alone.
    expect(pack([20, 300, 20], room)).toEqual([at(1, 'l'), at(2, 'l'), at(2, 'r')])
  })

  it('leaves a right page too small for any beat empty', () => {
    const narrow: Room = { first: 100, next: 100, right: 30, gap: 10 }
    expect(pack([80, 80, 80], narrow)).toEqual([at(1, 'l'), at(2, 'l'), at(3, 'l')])
  })

  it('places nothing without room, and nothing from the first unmeasured beat on', () => {
    expect(pack([10, 20], null)).toEqual([])
    expect(pack([10, undefined, 20], room)).toEqual([at(1, 'l')])
    expect(pack([undefined, 10], room)).toEqual([])
  })
})

describe('leavesOf', () => {
  it('counts the leaves the placed beats take, at least one', () => {
    expect(leavesOf([])).toBe(1)
    expect(leavesOf([at(1, 'l'), at(1, 'r')])).toBe(1)
    expect(leavesOf([at(1, 'l'), at(1, 'r'), at(2, 'l'), at(3, 'l')])).toBe(3)
  })
})
