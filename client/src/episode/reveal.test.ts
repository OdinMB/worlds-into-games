import { describe, expect, it } from 'vitest'

import type { Reveal } from '../api/types'
import { revealCount } from './reveal'

const part = { slot: 'asks', label: 'What it asks', facts: 'Water at the root.' } as const
const parts = [part, { ...part, slot: 'forbids' }, { ...part, slot: 'third' }] as const

function reveal(change: Partial<Reveal>): Reveal {
  return { parts: [...parts], hook: null, deciding: [], ...change }
}

describe('revealCount', () => {
  it('counts the parts turned face-up', () => {
    expect(revealCount(reveal({}))).toBe('3 parts')
    expect(revealCount(reveal({ parts: [part] }))).toBe('1 part')
  })

  it('adds what the threshold knew of the crew and what decided it, where the telling has them', () => {
    const hook = { line: 'The tree remembers his hands.', subject: 'zaid' }
    expect(revealCount(reveal({ hook, deciding: ['The water was poured.'] }))).toBe(
      '3 parts · what it knew of the crew · what decided it',
    )
    expect(revealCount(reveal({ deciding: ['a', 'b'] }))).toBe('3 parts · what decided it')
  })

  it('says what was hidden when there is nothing to count', () => {
    expect(revealCount(reveal({ parts: [] }))).toBe('what was hidden')
  })
})
