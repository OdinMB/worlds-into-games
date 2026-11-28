import { describe, expect, it } from 'vitest'

import type { HistoryEntry, Job } from '../api/types'
import { entry } from '../testing/fixtures'
import { isBusy, leftOut } from './busy'

const scout = (member: string): Job => ({ kind: 'scout', member, part: 'asks', patient: null, item: null })
const tend = (member: string, patient: string): Job => ({ kind: 'tend', member, part: null, patient, item: null })
const clue = (wording: string) => ({ wording, member: 'daoud' })

// a consequence as the content writes one: a sentence of about a hundred characters
const LONG = 'The well sends a walker’s empty words after them, and every word they say comes back late.'

function crossing(lines: Partial<HistoryEntry>): HistoryEntry {
  return { ...entry(0), ...lines }
}

describe('isBusy', () => {
  it('counts a line by the lines its words take: two long consequences fit, a job more does not', () => {
    const two = crossing({ gained: [LONG], lost: [LONG] })
    expect(isBusy(two)).toBe(false)
    expect(isBusy({ ...two, jobs: [scout('musa')] })).toBe(true)
  })

  it('counts the night’s rule as a line: five short lines with a night fit, six do not', () => {
    const five = crossing({ gained: ['a'], lost: ['b', 'c'], jobs: [scout('musa'), scout('nour')] })
    expect(isBusy(five)).toBe(false)
    expect(isBusy({ ...five, jobs: [...five.jobs, scout('idir')] })).toBe(true)
  })

  it('counts a Tend as two lines, and Given up by the length of its names', () => {
    const short = crossing({ gained: ['a'], lost: ['b'], spent: ['Frame Drum'], jobs: [tend('nour', 'musa')] })
    expect(isBusy(short)).toBe(false)
    expect(isBusy({ ...short, spent: ['Coil of Palm Rope', 'Clay Oil Lamp'] })).toBe(true)
  })

  it('counts a clue by the lines its sentence takes', () => {
    const night = crossing({ gained: ['a'], jobs: [scout('musa'), scout('nour')] })
    expect(isBusy({ ...night, clues: [clue('A string came off the flat.')] })).toBe(false)
    const long = 'A carter at the last well said a night guest came to his fire once, and he never learned his name.'
    expect(isBusy({ ...night, clues: [clue(long)] })).toBe(true)
  })
})

describe('leftOut', () => {
  it('names what the compact page leaves out of a busy entry, for its chip', () => {
    expect(leftOut(crossing({ spent: ['Rope'], jobs: [scout('musa'), scout('nour')], clues: [clue('x')] }))).toBe(
      'given up · 2 jobs · 1 clue',
    )
    expect(leftOut(crossing({ jobs: [tend('nour', 'musa')] }))).toBe('1 job')
    expect(leftOut(crossing({ gained: [LONG], lost: [LONG] }))).toBe('gained and lost in full')
  })
})
