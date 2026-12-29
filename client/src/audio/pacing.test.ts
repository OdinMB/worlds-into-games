import { describe, expect, it } from 'vitest'

import type { Effect } from './files'
import { nothingYet, paced, type Past } from './pacing'

const musa: Effect = { kind: 'crew', member: 'musa' }
const nour: Effect = { kind: 'crew', member: 'nour' }
const encounter: Effect = { kind: 'encounter', challenge: 'white-crust' }

/** The past once `effect`, `seconds` long, has sounded at `at`. */
function after(effect: Effect, at: number, past: Past = nothingYet, seconds = 1): Past {
  const start = paced(past, effect, at, seconds)
  if (start === null) throw new Error('left out')
  return start.past
}

describe('a crew member', () => {
  it('sounds again only after three minutes', () => {
    const past = after(musa, 100)
    expect(paced(past, musa, 279, 1)).toBeNull()
    expect(paced(past, musa, 280, 1)?.at).toBe(280)
  })

  it('leaves ten seconds after any other', () => {
    const past = after(musa, 100)
    expect(paced(past, nour, 109, 1)).toBeNull()
    expect(paced(past, nour, 110, 1)?.at).toBe(110)
  })
})

describe('an encounter', () => {
  it.each([1.5, 6])('waits for a Set out sound of %d seconds to end', (seconds) => {
    expect(paced(after({ kind: 'set-out' }, 50, nothingYet, seconds), encounter, 51, 1)?.at).toBe(50 + seconds)
  })

  it('sounds at once where none plays', () => {
    expect(paced(nothingYet, encounter, 51, 1)?.at).toBe(51)
    expect(paced(after({ kind: 'set-out' }, 50, nothingYet, 6), encounter, 60, 1)?.at).toBe(60)
  })
})

it('lets everything else sound at once, a Set out sound playing or not', () => {
  const past = after({ kind: 'set-out' }, 50, after(musa, 49), 3)
  for (const kind of ['choice', 'page-turn', 'set-out', 'gained', 'lost', 'grave'] as const) {
    expect(paced(past, { kind }, 51, 1)?.at).toBe(51)
  }
})
