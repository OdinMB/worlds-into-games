import { describe, expect, it } from 'vitest'

import { canBegin, CREW_SIZE, drawFive, togglePick, toNewRunRequest } from './crewPick'

const ten = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']

function picked(...ids: string[]): string[] {
  return ids.reduce(togglePick, [] as string[])
}

/** A stand-in for `Math.random` that gives back `values` in turn, over and over. */
function sequence(...values: number[]): () => number {
  let next = 0
  return () => values[next++ % values.length]
}

/** Draws that reach both ends of what `Math.random` gives, and the middle. */
const draws = [sequence(0), sequence(0.999999), sequence(0.5, 0.2, 0.9, 0.1, 0.7)]

describe('drawing five at random', () => {
  it('draws five different members, all from the crew', () => {
    for (const random of draws) {
      const five = drawFive(ten, random)
      expect(five).toHaveLength(CREW_SIZE)
      expect(new Set(five).size).toBe(CREW_SIZE)
      for (const member of five) expect(ten).toContain(member)
    }
  })

  it('draws the same five from the same chances, and another five from others', () => {
    expect(drawFive(ten, sequence(0.3, 0.8, 0.1))).toEqual(drawFive(ten, sequence(0.3, 0.8, 0.1)))
    const low = drawFive(ten, sequence(0)).sort()
    const high = drawFive(ten, sequence(0.999999)).sort()
    expect(low).not.toEqual(high)
  })

  it('draws a five the player can set out with', () => {
    expect(canBegin(drawFive(ten))).toBe(true)
  })

  it('draws every member, and no empty place, from a crew of fewer than five', () => {
    expect(drawFive(['a', 'b', 'c'], sequence(0.5)).sort()).toEqual(['a', 'b', 'c'])
  })
})

describe('crew pick', () => {
  it('picks up to five, and a sixth is not taken', () => {
    const five = picked(...ten.slice(0, CREW_SIZE))
    expect(five).toHaveLength(CREW_SIZE)
    expect(togglePick(five, 'f')).toEqual(five)
  })

  it('picking a member again puts them back', () => {
    expect(picked('a', 'b', 'a')).toEqual(['b'])
  })

  it('begins only with exactly five', () => {
    expect(canBegin(picked('a', 'b', 'c', 'd'))).toBe(false)
    expect(canBegin(picked('a', 'b', 'c', 'd', 'e'))).toBe(true)
  })

  it('asks for the five picked', () => {
    expect(toNewRunRequest(picked('c', 'a', 'e', 'b', 'd'))).toEqual({
      crew: ['c', 'a', 'e', 'b', 'd'],
    })
  })
})
