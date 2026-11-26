import { describe, expect, it } from 'vitest'

import type { TellingEvent } from '../api/types'
import { member, played, runView, step, stepEnd } from '../testing/fixtures'
import { readOn } from './reading'

const run = runView([member('halima')])
const told: TellingEvent = {
  name: 'told',
  data: { epilogue: '', picture: '', debrief: [], reveal: { parts: [], hook: null, deciding: [] }, run },
}
const untold: TellingEvent = { name: 'untold', data: { failure: 'refusal', run } }
const lost = { name: 'A rope gone', kind: 'lost', grave: false, target: null } as const

describe('readOn', () => {
  it('offers nothing before the step has ended', () => {
    expect(readOn(played([]), 1)).toBeNull()
    expect(readOn(played([step(1)]), 1)).toBeNull()
  })

  it('turns to the next step once this one has ended, with or without a consequence', () => {
    expect(readOn(played([step(1), stepEnd(1)]), 1)).toEqual({ kind: 'step', n: 2 })
    expect(readOn(played([step(1), stepEnd(1, lost)]), 1)).toEqual({ kind: 'step', n: 2 })
    expect(readOn(played([step(1), stepEnd(1), step(2), stepEnd(2)]), 2)).toEqual({
      kind: 'step',
      n: 3,
    })
  })

  it('turns to the told page from the last step only once the telling is told', () => {
    const three = [step(1), stepEnd(1), step(2), stepEnd(2), step(3), stepEnd(3)]
    expect(readOn(played(three), 3)).toBeNull()
    expect(readOn(played([...three, told]), 3)).toEqual({ kind: 'told' })
    expect(readOn(played([...three, told]), 2)).toEqual({ kind: 'step', n: 3 })
  })

  it('turns to the told page from any step once the telling is untold', () => {
    expect(readOn(played([step(1), untold]), 1)).toEqual({ kind: 'told' })
    expect(readOn(played([step(1), stepEnd(1), step(2), untold]), 1)).toEqual({ kind: 'told' })
    expect(readOn(played([untold]), 1)).toEqual({ kind: 'told' })
  })
})
