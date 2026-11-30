import { describe, expect, it } from 'vitest'

import { member } from '../testing/fixtures'
import { cardinal, counted, flagWords, flagsOf, forwardStatus, ordinal } from './names'

describe('the book’s words', () => {
  it('counts in words from First, and in figures past the table', () => {
    expect(ordinal(1)).toBe('First')
    expect(ordinal(8)).toBe('Eighth')
    expect(ordinal(20)).toBe('Twentieth')
    expect(ordinal(21)).toBe('21th')
  })

  it('says how many in words from One, and in figures past the table', () => {
    expect(cardinal(1)).toBe('One')
    expect(cardinal(3)).toBe('Three')
    expect(cardinal(10)).toBe('Ten')
    expect(cardinal(11)).toBe('11')
  })

  it('counts things in figures, one in the singular, and none as nothing to say', () => {
    expect(counted(1, 'clue', 'clues')).toBe('1 clue')
    expect(counted(3, 'part face-up', 'parts face-up')).toBe('3 parts face-up')
    expect(counted(0, 'clue', 'clues')).toBeNull()
  })
})

describe('a member’s standing', () => {
  const fresh = member('musa')
  const hurt = member('selma', null, 'wounded')

  it('tells the loadout picker the wounds someone would carry forward', () => {
    expect(forwardStatus(hurt)).toBe("wounded · selma's wound")
    expect(forwardStatus(fresh)).toBe('fresh')
  })

  it('flags a wounded member and no one else', () => {
    expect(flagsOf(hurt)).toEqual(['wounded'])
    expect(flagsOf(fresh)).toEqual([])
  })

  it('says a member’s flags in words, and nothing for no flags', () => {
    expect(flagWords(flagsOf(hurt))).toBe('wounded')
    expect(flagWords(flagsOf(fresh))).toBeNull()
  })

  it('leaves out of the flags’ words what a visible status word already says', () => {
    expect(flagWords(flagsOf(hurt), 'wounded')).toBeNull()
    expect(flagWords(flagsOf(hurt), 'fresh')).toBe('wounded')
  })
})
