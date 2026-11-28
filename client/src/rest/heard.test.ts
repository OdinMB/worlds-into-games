import { describe, expect, it } from 'vitest'

import type { Ahead, FaceUp, HeardClue, ThresholdView } from '../api/types'
import { ahead, atRest, member, threshold } from '../testing/fixtures'
import { heardAhead, heardCount } from './heard'

const part: FaceUp = { slot: 'asks', label: 'What it asks', facts: 'Water at the root.' }
const clue = (wording: string): HeardClue => ({ wording, place: 'The Salt Market' })

/** The next threshold, the fourth, with what recon turned up there. */
function next(change: Partial<ThresholdView> = {}): ThresholdView {
  return { ...threshold('The Lender of Shade'), index: 3, ...change }
}

function later(index: number, change: Partial<Ahead> = {}): Ahead {
  return { ...ahead(index), clues: [clue(`Of the ${index}th.`)], ...change }
}

const crew = [member('musa')]

describe('heardAhead', () => {
  it('puts the next threshold first where recon turned something up there, then the later ones in road order', () => {
    const run = atRest(crew, { next: next({ face_up: [part] }), ahead: [later(4), later(5)] })
    expect(heardAhead(run).map((heard) => heard.index)).toEqual([3, 4, 5])
  })

  it('leaves out the next threshold while recon has turned up nothing there', () => {
    const run = atRest(crew, { next: next(), ahead: [later(5)] })
    expect(heardAhead(run).map((heard) => heard.index)).toEqual([5])
    expect(heardAhead(atRest(crew, { next: next() }))).toEqual([])
  })

  it('takes the next threshold with a clue heard alone, and its name and picture from its challenge', () => {
    const run = atRest(crew, { next: next({ clues: [clue('It drinks at dusk.')] }) })
    const [first] = heardAhead(run)
    expect(first).toMatchObject({ index: 3, name: 'The Lender of Shade', picture: 'p' })
    expect(first.clues).toEqual([clue('It drinks at dusk.')])
  })

  it('keeps each threshold’s own finds with it', () => {
    const fifth = later(4, { face_up: [part], clues: [] })
    const run = atRest(crew, { next: next({ clues: [clue('a')] }), ahead: [fifth] })
    const heard = heardAhead(run)
    expect(heard.map((one) => [one.face_up.length, one.clues.length])).toEqual([
      [0, 1],
      [1, 0],
    ])
  })
})

describe('heardCount', () => {
  it('counts the thresholds, then the parts turned face-up and the clues heard across them', () => {
    const run = atRest(crew, {
      next: next({ face_up: [part], clues: [clue('a')] }),
      ahead: [later(4), later(5, { clues: [clue('b'), clue('c')] })],
    })
    expect(heardCount(heardAhead(run))).toBe('3 thresholds · 1 part face-up · 4 clues')
  })

  it('names one of each in the singular and leaves out what was not found', () => {
    const run = atRest(crew, { next: next(), ahead: [later(4)] })
    expect(heardCount(heardAhead(run))).toBe('1 threshold · 1 clue')
  })
})
