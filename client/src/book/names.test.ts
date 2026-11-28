import { describe, expect, it } from 'vitest'

import type { Job } from '../api/types'
import { member, runView, tonight } from '../testing/fixtures'
import {
  campStatus,
  campWords,
  counted,
  flagWords,
  flagsOf,
  forwardStatus,
  ordinal,
} from './names'

const watch = (who: string): Job => ({
  kind: 'scout',
  member: who,
  part: 'asks',
  patient: null,
  item: null,
})

describe('the book’s words', () => {
  it('counts in words from First, and in figures past the table', () => {
    expect(ordinal(1)).toBe('First')
    expect(ordinal(8)).toBe('Eighth')
    expect(ordinal(20)).toBe('Twentieth')
    expect(ordinal(21)).toBe('21th')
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
  const lost = member('halima', null, 'lost')
  const run = runView([fresh, hurt, lost], {
    night: { ...tonight, jobs: [watch('musa'), watch('selma')] },
  })

  it('tells the loadout picker the wounds someone would carry forward', () => {
    expect(forwardStatus(hurt)).toBe("wounded · selma's wound")
    expect(forwardStatus(fresh)).toBe('fresh')
  })

  it('tags a member at camp with their job first, then their wound', () => {
    expect(campStatus(run, fresh)).toEqual(['on watch', null])
    expect(campStatus(runView([hurt]), hurt)).toEqual(['wounded', "selma's wound"])
    expect(campStatus(runView([fresh]), fresh)).toEqual(['fresh', null])
  })

  it('names a lineup figure with every word of its tag, and a wound its icon shows that the tag leaves out', () => {
    expect(campWords(run, hurt)).toEqual(['on watch', 'wounded'])
    expect(campWords(runView([hurt]), hurt)).toEqual(['wounded', "selma's wound"])
    expect(campWords(run, fresh)).toEqual(['on watch'])
    expect(campWords(runView([fresh]), fresh)).toEqual(['fresh'])
  })

  it('flags a member in the loadout picker for a job tonight, then a wound, and a fresh one for nothing', () => {
    expect(flagsOf(runView([fresh]), fresh)).toEqual([])
    expect(flagsOf(run, fresh)).toEqual(['job'])
    expect(flagsOf(runView([hurt]), hurt)).toEqual(['wounded'])
    expect(flagsOf(run, hurt)).toEqual(['job', 'wounded'])
  })

  it('says a member’s flags in words, the wound first, and nothing for no flags', () => {
    expect(flagWords([])).toBeNull()
    expect(flagWords(flagsOf(runView([fresh]), fresh))).toBeNull()
    expect(flagWords(flagsOf(runView([hurt]), hurt))).toBe('wounded')
    expect(flagWords(flagsOf(run, fresh))).toBe('works a job tonight')
    // flagsOf gives the job first; the words still lead with the wound
    expect(flagWords(flagsOf(run, hurt))).toBe('wounded and works a job tonight')
  })

  it('has no job to read when the run has no night', () => {
    expect(campStatus(runView([fresh], { night: null }), fresh)).toEqual(['fresh', null])
  })
})
