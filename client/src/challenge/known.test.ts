import { describe, expect, it } from 'vitest'

import type { ThresholdView } from '../api/types'
import { threshold } from '../testing/fixtures'
import { knownCount } from './known'

function ahead(change: Partial<ThresholdView>, signs: string[] = []): ThresholdView {
  const base = threshold()
  return { ...base, ...change, challenge: { ...base.challenge, signs } }
}

const dusk = { id: 'dusk', name: 'Dusk', description: 'The sun is down.' }
const calm = { id: 'calm', name: 'Dead Calm', description: 'Not a breath of wind.' }
const clue = (wording: string) => ({ wording, place: 'The Salt Market' })
const part = { slot: 'asks', label: 'What it asks', facts: 'Water at the root.' } as const

describe('knownCount', () => {
  it('counts the signs with the threshold’s conditions among them, then rumours, clues and parts face-up', () => {
    const view = ahead(
      { conditions: [dusk, calm], rumours: ['It drinks.'], clues: [clue('a'), clue('b')], face_up: [part] },
      ['one', 'two', 'three'],
    )
    expect(knownCount(view)).toBe('5 signs · 1 rumour · 2 clues · 1 part face-up')
  })

  it('names one of each in the singular and many in the plural', () => {
    expect(knownCount(ahead({ rumours: ['a', 'b'], face_up: [part, { ...part, slot: 'third' }] }, ['one']))).toBe(
      '1 sign · 2 rumours · 2 parts face-up',
    )
  })

  it('leaves out what the crew have none of', () => {
    expect(knownCount(ahead({ conditions: [dusk] }))).toBe('1 sign')
    expect(knownCount(ahead({ clues: [clue('a')] }, ['one', 'two']))).toBe('2 signs · 1 clue')
  })

  it('speaks of the stakes alone when the crew know nothing else', () => {
    expect(knownCount(ahead({}))).toBe('what is at stake')
  })
})
