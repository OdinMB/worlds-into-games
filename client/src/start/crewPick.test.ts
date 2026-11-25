import { describe, expect, it } from 'vitest'

import { canBegin, CREW_SIZE, togglePick, toNewRunRequest } from './crewPick'

const ten = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']

function picked(...ids: string[]): string[] {
  return ids.reduce(togglePick, [] as string[])
}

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
