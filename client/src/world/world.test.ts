import { describe, expect, it } from 'vitest'

import { fill } from './world'

describe('fill', () => {
  it('puts each value where its placeholder stands, as often as it stands there', () => {
    expect(fill('{name} walks. {name} waits.', { name: 'Musa' })).toBe('Musa walks. Musa waits.')
    expect(fill('The road ends.', { place: 'Noon City' })).toBe('The road ends.')
  })

  it('writes a value as it is, whatever it holds', () => {
    expect(fill('It ends at {place}.', { place: '{name} $& $1' })).toBe('It ends at {name} $& $1.')
  })
})
