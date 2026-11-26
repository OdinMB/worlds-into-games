import { describe, expect, it } from 'vitest'

import type { RunView, TellingEvent } from '../api/types'
import { initialPlayback } from '../episode/playback'
import { entry, member, played, runView, step, stepEnd } from '../testing/fixtures'
import {
  drawn,
  folio,
  parseHash, rank, resolve, tabOf, toHash, type EpisodeRoute, type Route } from './route'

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
    expect(resolve({ kind: 'step', n: 2 }, night, firstStep)).toEqual({
      kind: 'camp',
    })
    expect(resolve({ kind: 'told' }, night, firstStep)).toEqual({ kind: 'camp' })
  })

  it('keeps a step or the told page the telling has not reached yet, so the URL keeps the place', () => {
    // A reload replays the telling from empty, and Read on may name a step whose title is
    // still streaming: the asked route stands, and only what is drawn waits (`drawn`).
    expect(resolve({ kind: 'step', n: 3 }, telling, firstStep)).toEqual({
      kind: 'step',
      n: 3,
    })
    expect(resolve({ kind: 'told' }, telling, firstStep)).toEqual({ kind: 'told' })
  })
})

describe('drawn', () => {
  it('draws the last step told for a step beyond them, step 1 while waiting', () => {
    expect(drawn({ kind: 'step', n: 3 }, initialPlayback)).toEqual(firstStep)
    const two = played([step(1), stepEnd(1), step(2)])
    expect(drawn({ kind: 'step', n: 3 }, two)).toEqual({ kind: 'step', n: 2 })
    expect(drawn({ kind: 'step', n: 2 }, two)).toEqual({ kind: 'step', n: 2 })
    const retold = played([step(1), stepEnd(1), step(2), { name: 'retold', data: {} }])
    expect(drawn({ kind: 'step', n: 2 }, retold)).toEqual(firstStep)
  })

  it('draws the last step for the told page until the telling is told or untold', () => {
    const two = played([step(1), stepEnd(1), step(2)])
    expect(drawn({ kind: 'told' }, two)).toEqual({ kind: 'step', n: 2 })
    const done = played([step(1), stepEnd(1), told])
    expect(drawn({ kind: 'told' }, done)).toEqual({ kind: 'told' })
    const untold = played([{ name: 'untold', data: { failure: 'refusal', run: night } }])
    expect(drawn({ kind: 'told' }, untold)).toEqual({ kind: 'told' })
  })

  it('draws any other spread as it is', () => {
    expect(drawn({ kind: 'camp' }, initialPlayback)).toEqual({ kind: 'camp' })
  })
})

describe('resolve, beyond the episode', () => {

  it('opens Camp for a member who stayed behind or is not in the crew', () => {
    expect(resolve({ kind: 'crew', id: 'musa' }, night, firstStep)).toEqual({
      kind: 'crew',
      id: 'musa',
    })
    for (const id of ['nour', 'nobody']) {
      expect(resolve({ kind: 'crew', id }, night, firstStep)).toEqual({
        kind: 'camp',
      })
    }
  })

  it('opens Camp for an unknown hash at a night, and the reader’s step during a telling', () => {
    expect(resolve(null, night, firstStep)).toEqual({ kind: 'camp' })
    const second: EpisodeRoute = { kind: 'step', n: 2 }
    expect(resolve(null, telling, second)).toEqual(second)
    expect(resolve({ kind: 'challenge' }, telling, second)).toEqual(second)
    expect(resolve({ kind: 'challenge' }, night, second)).toEqual({ kind: 'challenge' })
  })

  it('opens the oldest History spread for a page past it', () => {
    const three = runView(crew, { history: [entry(0), entry(1), entry(2)] })
    expect(resolve({ kind: 'history', page: 2 }, three, firstStep)).toEqual({
      kind: 'history',
      page: 2,
    })
    expect(resolve({ kind: 'history', page: 5 }, three, firstStep)).toEqual({
      kind: 'history',
      page: 2,
    })
    expect(resolve({ kind: 'history', page: 2 }, night, firstStep)).toEqual({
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
