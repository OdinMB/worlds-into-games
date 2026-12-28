import { describe, expect, it } from 'vitest'

import type { Route } from '../book/route'
import { trackFor } from './track'

const road = 'caravan-of-nights'
const quiet = 'thousand-and-one'

const told: Route = { kind: 'told' }
const reading: Route[] = [
  { kind: 'step', n: 1 },
  told,
  { kind: 'past', crossing: 1, part: { kind: 'step', n: 2 } },
  { kind: 'past', crossing: 1, part: told },
  { kind: 'rest' },
]
const reference: Route[] = [
  { kind: 'crew', id: 'musa' },
  { kind: 'items' },
  { kind: 'rites' },
  { kind: 'history', page: 1 },
  { kind: 'settings' },
]

describe('the track for a spread', () => {
  it('is the lively one on the road, whatever played', () => {
    for (const route of [null, { kind: 'challenge' }, { kind: 'end' }] as const) {
      expect(trackFor(route, quiet)).toBe(road)
      expect(trackFor(route, null)).toBe(road)
    }
  })

  it('is the quiet one for a story, told or read again, and at a resting place', () => {
    for (const route of reading) expect(trackFor(route, road)).toBe(quiet)
  })

  it('stays what it is on a spread one looks something up on, the lively one at first', () => {
    for (const route of reference) {
      expect(trackFor(route, quiet)).toBe(quiet)
      expect(trackFor(route, road)).toBe(road)
      expect(trackFor(route, null)).toBe(road)
    }
  })
})
