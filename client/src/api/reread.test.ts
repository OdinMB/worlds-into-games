import { describe, expect, it } from 'vitest'

import { member, runView } from '../testing/fixtures'
import { changeTaken, differs, endTaken, setOutTaken, standing } from './reread'
import type { RunEnd } from './types'

const crew = [member('halima', 'palm-rope')]
const held = runView(crew, { position: 2 })
const telling = runView(crew, { position: 2, phase: 'telling' })
const crossed = runView(crew, { position: 3 })
const tellingNext = runView(crew, { position: 3, phase: 'telling' })
const ended = (reason: RunEnd['reason']) =>
  runView(crew, { position: 3, phase: 'ended', next: null, end: { reason, at: 2 } })
const exchanged = runView([member('halima', null)], { position: 2, spares: ['palm-rope'] })

describe('where a run read again stands', () => {
  it('is before the threshold, telling it, or past it', () => {
    expect(standing(held, 2)).toBe('before')
    expect(standing(telling, 2)).toBe('telling')
    expect(standing(crossed, 2)).toBe('past')
    expect(standing(tellingNext, 2)).toBe('past')
    expect(standing(ended('too-few-walk'), 2)).toBe('past')
  })
})

describe('an action whose answer was lost', () => {
  it('was taken, for a Set out, where the threshold is told or crossed', () => {
    for (const fresh of [telling, crossed, ended('arrived')]) expect(setOutTaken(held, fresh, true)).toBe(true)
    expect(setOutTaken(held, held, true)).toBe(false)
    expect(setOutTaken(held, null, true)).toBe(false)
  })

  it('was taken, for a Set out, also where the server refused a second one', () => {
    expect(setOutTaken(held, telling, false)).toBe(true)
  })

  it('was taken, for the end of a run, only where the run is over', () => {
    expect(endTaken(held, null, true)).toBe(true)
    expect(endTaken(held, held, true)).toBe(false)
    expect(endTaken(held, exchanged, true)).toBe(false)
  })

  it('was taken, for any other change, where the run has changed and nobody refused it', () => {
    expect(changeTaken(held, exchanged, true)).toBe(true)
    expect(changeTaken(held, exchanged, false)).toBe(false)
    expect(changeTaken(held, structuredClone(held), true)).toBe(false)
    expect(changeTaken(held, null, true)).toBe(false)
  })
})

describe('a run read again', () => {
  it('differs from the one held only in what it says', () => {
    expect(differs(held, structuredClone(held))).toBe(false)
    expect(differs(held, exchanged)).toBe(true)
  })
})
