import { describe, expect, it } from 'vitest'

import type { Effect } from './files'
import { nothingYet, paced, type Past } from './pacing'

const musa: Effect = { kind: 'crew', member: 'musa' }
const nour: Effect = { kind: 'crew', member: 'nour' }
const encounter: Effect = { kind: 'encounter', challenge: 'white-crust' }

/** The past once `effect` has sounded at `at`. */
function after(effect: Effect, at: number, past: Past = nothingYet): Past {
  const start = paced(past, effect, at)
  if (start === null) throw new Error('left out')
  return start.past
}

describe('a crew member', () => {
  it('sounds again only after three minutes', () => {
    const past = after(musa, 100)
    expect(paced(past, musa, 279)).toBeNull()
    expect(paced(past, musa, 280)?.at).toBe(280)
  })

  it('leaves ten seconds after any other', () => {
    const past = after(musa, 100)
    expect(paced(past, nour, 109)).toBeNull()
    expect(paced(past, nour, 110)?.at).toBe(110)
  })

  it('counts for nothing where it was left out', () => {
    const past = after(musa, 100)
    expect(paced(past, nour, 105)).toBeNull()
    expect(paced(past, nour, 110)).not.toBeNull()
  })
})

describe('an encounter', () => {
  it('waits for a Set out sound to end', () => {
    const start = paced(after({ kind: 'set-out' }, 50), encounter, 51)
    expect(start!.at).toBeGreaterThan(52)
    expect(start!.at).toBeLessThan(54)
  })

  it('sounds at once where none plays', () => {
    expect(paced(nothingYet, encounter, 51)?.at).toBe(51)
    expect(paced(after({ kind: 'set-out' }, 50), encounter, 60)?.at).toBe(60)
  })
})

it('lets everything else sound at once, a Set out sound playing or not', () => {
  const past = after({ kind: 'set-out' }, 50, after(musa, 49))
  for (const kind of ['choice', 'page-turn', 'set-out', 'gained', 'lost', 'grave'] as const) {
    expect(paced(past, { kind }, 51)?.at).toBe(51)
  }
})
