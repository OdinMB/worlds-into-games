import { describe, expect, it } from 'vitest'

import type { RunView, TellingEvent } from '../api/types'
import { initialPlayback } from '../episode/playback'
import { entry, member, played, runView, step, stepEnd } from '../testing/fixtures'
import { folio, parseHash, rank, resolve, tabOf, toHash, type EpisodeRoute, type Route } from './route'

const crew = [member('halima'), member('musa'), member('nour', null, 'lost'), member('selma')]
const night = runView(crew)
const telling = runView(crew, { phase: 'telling' })
const firstStep: EpisodeRoute = { kind: 'step', n: 1 }
const told: TellingEvent = {
  name: 'told',
  data: {
    epilogue: '',
    picture: '',
    debrief: [],
    reveal: { parts: [], hook: null, deciding: [] },
    run: night,
  },
}

const ROUTES: Route[] = [
  { kind: 'challenge' },
  { kind: 'camp' },
  { kind: 'history', page: 1 },
  { kind: 'history', page: 3 },
  { kind: 'crew', id: 'selma' },
  { kind: 'step', n: 1 },
  { kind: 'step', n: 3 },
  { kind: 'told' },
]

describe('routes', () => {
  it('parses every route it formats', () => {
    for (const route of ROUTES) expect(parseHash(toHash(route))).toEqual(route)
    expect(parseHash('#history')).toEqual({ kind: 'history', page: 1 })
  })

  it('knows no other hash', () => {
    for (const hash of ['', '#', '#nowhere', '#step-0', '#step-x', '#history-0', '#crew-']) {
      expect(parseHash(hash)).toBeNull()
    }
  })
})

describe('resolve', () => {
  it('opens Camp for a step or the told page while no threshold is told', () => {
    expect(resolve({ kind: 'step', n: 2 }, night, initialPlayback, firstStep)).toEqual({
      kind: 'camp',
    })
    expect(resolve({ kind: 'told' }, night, initialPlayback, firstStep)).toEqual({ kind: 'camp' })
  })

  it('opens the last step told for a step beyond them, step 1 while waiting', () => {
    expect(resolve({ kind: 'step', n: 3 }, telling, initialPlayback, firstStep)).toEqual(firstStep)
    const two = played([step(1), stepEnd(1), step(2)])
    expect(resolve({ kind: 'step', n: 3 }, telling, two, firstStep)).toEqual({ kind: 'step', n: 2 })
    expect(resolve({ kind: 'step', n: 2 }, telling, two, firstStep)).toEqual({ kind: 'step', n: 2 })
    const retold = played([step(1), stepEnd(1), step(2), { name: 'retold', data: {} }])
    expect(resolve({ kind: 'step', n: 2 }, telling, retold, firstStep)).toEqual(firstStep)
  })

  it('opens the last step for the told page until the telling is told or untold', () => {
    const two = played([step(1), stepEnd(1), step(2)])
    expect(resolve({ kind: 'told' }, telling, two, firstStep)).toEqual({ kind: 'step', n: 2 })
    const done = played([step(1), stepEnd(1), told])
    expect(resolve({ kind: 'told' }, telling, done, firstStep)).toEqual({ kind: 'told' })
    const untold = played([{ name: 'untold', data: { failure: 'refusal', run: night } }])
    expect(resolve({ kind: 'told' }, telling, untold, firstStep)).toEqual({ kind: 'told' })
  })

  it('opens Camp for a member who stayed behind or is not in the crew', () => {
    expect(resolve({ kind: 'crew', id: 'musa' }, night, initialPlayback, firstStep)).toEqual({
      kind: 'crew',
      id: 'musa',
    })
    for (const id of ['nour', 'nobody']) {
      expect(resolve({ kind: 'crew', id }, night, initialPlayback, firstStep)).toEqual({
        kind: 'camp',
      })
    }
  })

  it('opens Camp for an unknown hash at a night, and the reader’s step during a telling', () => {
    expect(resolve(null, night, initialPlayback, firstStep)).toEqual({ kind: 'camp' })
    const three = played([step(1), stepEnd(1), step(2), stepEnd(2), step(3)])
    const second: EpisodeRoute = { kind: 'step', n: 2 }
    expect(resolve(null, telling, three, second)).toEqual(second)
    expect(resolve({ kind: 'challenge' }, telling, three, second)).toEqual(second)
    expect(resolve({ kind: 'challenge' }, night, three, second)).toEqual({ kind: 'challenge' })
    // The reader's step is resolved too: a step not yet told opens the last there is.
    expect(resolve(null, telling, initialPlayback, second)).toEqual(firstStep)
  })

  it('opens the oldest History spread for a page past it', () => {
    const three = runView(crew, { history: [entry(0), entry(1), entry(2)] })
    expect(resolve({ kind: 'history', page: 2 }, three, initialPlayback, firstStep)).toEqual({
      kind: 'history',
      page: 2,
    })
    expect(resolve({ kind: 'history', page: 5 }, three, initialPlayback, firstStep)).toEqual({
      kind: 'history',
      page: 2,
    })
    expect(resolve({ kind: 'history', page: 2 }, night, initialPlayback, firstStep)).toEqual({
      kind: 'history',
      page: 1,
    })
  })
})

describe('the book’s order', () => {
  const walking = ['halima', 'musa', 'selma']

  it('ranks History, Challenge, the steps, the told page, Camp, then the crew in camp-line order', () => {
    const order: Route[] = [
      { kind: 'history', page: 2 },
      { kind: 'history', page: 1 },
      { kind: 'challenge' },
      { kind: 'step', n: 1 },
      { kind: 'step', n: 2 },
      { kind: 'step', n: 3 },
      { kind: 'told' },
      { kind: 'camp' },
      { kind: 'crew', id: 'halima' },
      { kind: 'crew', id: 'musa' },
      { kind: 'crew', id: 'selma' },
    ]
    const ranks = order.map((route) => rank(route, walking))
    expect(ranks.every((r, i) => i === 0 || r > ranks[i - 1])).toBe(true)
  })

  it('numbers the pages with the History spreads first, oldest first', () => {
    const run: RunView = runView(crew, { history: [entry(0), entry(1), entry(2)] })
    expect(folio({ kind: 'history', page: 2 }, run)).toBe(2)
    expect(folio({ kind: 'history', page: 1 }, run)).toBe(4)
    expect(folio({ kind: 'challenge' }, run)).toBe(6)
    expect(folio({ kind: 'step', n: 1 }, run)).toBe(8)
    expect(folio({ kind: 'camp' }, run)).toBe(16)
    expect(folio({ kind: 'crew', id: 'musa' }, run)).toBe(20)
    expect(folio({ kind: 'challenge' }, night)).toBe(4)
  })

  it('puts the steps and the told page under Challenge, and the crew under Camp', () => {
    expect(tabOf({ kind: 'history', page: 2 })).toBe('history')
    expect(tabOf({ kind: 'step', n: 2 })).toBe('challenge')
    expect(tabOf({ kind: 'told' })).toBe('challenge')
    expect(tabOf({ kind: 'crew', id: 'musa' })).toBe('camp')
  })
})
