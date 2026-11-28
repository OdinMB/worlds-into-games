import { describe, expect, it } from 'vitest'

import type { TellingEvent } from '../api/types'
import { initialPlayback } from '../episode/playback'
import { entry, member, played, runView, step, stepEnd } from '../testing/fixtures'
import {
  direction,
  drawn,
  parseHash,
  rank,
  resolve,
  spreadKey,
  tabOf,
  toHash,
  type Asked,
  type EpisodeRoute,
  type Route,
} from './route'

const crew = [member('halima'), member('musa'), member('nour', null, 'lost'), member('selma')]
const night = runView(crew)
const telling = runView(crew, { phase: 'telling' })
const CREW: Asked = { kind: 'crew', id: null }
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
  { kind: 'items' },
  { kind: 'rites' },
  { kind: 'history', page: 1 },
  { kind: 'history', page: 3 },
  { kind: 'crew', id: 'selma' },
  { kind: 'step', n: 1 },
  { kind: 'step', n: 3 },
  { kind: 'told' },
  { kind: 'end' },
  { kind: 'past', crossing: 1, part: { kind: 'step', n: 1 } },
  { kind: 'past', crossing: 12, part: { kind: 'step', n: 3 } },
  { kind: 'past', crossing: 4, part: { kind: 'told' } },
]

describe('routes', () => {
  it('parses every route it formats', () => {
    for (const route of ROUTES) expect(parseHash(toHash(route))).toEqual(route)
    expect(parseHash('#history')).toEqual({ kind: 'history', page: 1 })
  })

  it('names the spreads by their tab: the crew with no member named yet, the items, the rites', () => {
    expect(parseHash('#crew')).toEqual(CREW)
    expect(parseHash('#items')).toEqual({ kind: 'items' })
    expect(parseHash('#rites')).toEqual({ kind: 'rites' })
  })

  it('knows no other hash, an old Camp link among them', () => {
    for (const hash of ['', '#', '#nowhere', '#camp', '#step-0', '#step-x', '#history-0', '#crew-']) {
      expect(parseHash(hash)).toBeNull()
    }
  })

  it('knows no re-reading but of a crossing counted from 1, at a step or its told page', () => {
    for (const hash of [
      '#past-0-told',
      '#past-1',
      '#past-1-step-4',
      '#past-1-step-0',
      '#past-x-told',
      '#past-1-told-2',
      '#history-1-told',
    ]) {
      expect(parseHash(hash)).toBeNull()
    }
  })
})

describe('resolve', () => {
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

describe('resolve, where the ask opens nothing of its own', () => {
  const second: EpisodeRoute = { kind: 'step', n: 2 }

  it('opens Challenge at a night for no hash, an unknown one, a step or the told page, and the run end', () => {
    const asked: (Asked | null)[] = [
      null,
      parseHash('#camp'),
      parseHash('#nowhere'),
      { kind: 'step', n: 2 },
      { kind: 'told' },
      { kind: 'end' },
      { kind: 'challenge' },
    ]
    for (const route of asked) {
      expect(resolve(route, night, second)).toEqual({ kind: 'challenge' })
    }
  })

  it('opens the reader’s step during a telling for no hash, an unknown one, Challenge and the run end', () => {
    const asked: (Asked | null)[] = [
      null,
      parseHash('#camp'),
      parseHash('#nowhere'),
      { kind: 'end' },
      { kind: 'challenge' },
    ]
    for (const route of asked) expect(resolve(route, telling, second)).toEqual(second)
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
    expect(drawn({ kind: 'items' }, initialPlayback)).toEqual({ kind: 'items' })
  })
})

describe('resolve, beyond the episode', () => {
  it('opens a walking member as asked', () => {
    expect(resolve({ kind: 'crew', id: 'musa' }, night, firstStep)).toEqual({
      kind: 'crew',
      id: 'musa',
    })
  })

  it('opens the first walking member in camp-line order for Crew with no member named', () => {
    expect(resolve(CREW, night, firstStep)).toEqual({ kind: 'crew', id: 'halima' })
    const firstStayedBehind = runView([member('nour', null, 'lost'), member('musa'), member('selma')])
    expect(resolve(CREW, firstStayedBehind, firstStep)).toEqual({ kind: 'crew', id: 'musa' })
  })

  it('opens the first walking member for a member who stayed behind or is not in the crew', () => {
    for (const id of ['nour', 'nobody']) {
      expect(resolve({ kind: 'crew', id }, night, firstStep)).toEqual({ kind: 'crew', id: 'halima' })
    }
  })

  it('opens Crew, Items and Rites at a night and during a telling', () => {
    const asked: Route[] = [{ kind: 'crew', id: 'selma' }, { kind: 'items' }, { kind: 'rites' }]
    for (const route of asked) {
      expect(resolve(route, night, firstStep)).toEqual(route)
      expect(resolve(route, telling, firstStep)).toEqual(route)
    }
    expect(resolve(CREW, telling, firstStep)).toEqual({ kind: 'crew', id: 'halima' })
  })

  it('opens what an ask with no spread of its own opens when no one walks to show on Crew', () => {
    const allBehind = [member('nour', null, 'lost'), member('idir', null, 'lost')]
    const second: EpisodeRoute = { kind: 'step', n: 2 }
    const asks: Asked[] = [CREW, { kind: 'crew', id: 'nour' }]
    for (const asked of asks) {
      expect(resolve(asked, runView(allBehind), second)).toEqual({ kind: 'challenge' })
      expect(resolve(asked, runView(allBehind, { phase: 'telling' }), second)).toEqual(second)
    }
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

describe('resolve, the run’s frame', () => {
  const three = [entry(0), entry(1), entry(2)]
  const ended = runView(crew, {
    phase: 'ended',
    position: 3,
    next: null,
    night: null,
    history: three,
    end: { reason: 'too-few-walk', at: 2 },
  })
  const crossed = runView(crew, { history: three, position: 3 })
  const reading = (crossing: number): Route => ({ kind: 'past', crossing, part: firstStep })

  it('opens the run end for every spread of the run but History and its re-readings once it has ended', () => {
    const asked: (Asked | null)[] = [
      null,
      { kind: 'challenge' },
      { kind: 'step', n: 2 },
      { kind: 'told' },
      CREW,
      { kind: 'crew', id: 'musa' },
      { kind: 'items' },
      { kind: 'rites' },
      { kind: 'end' },
    ]
    for (const route of asked) expect(resolve(route, ended, firstStep)).toEqual({ kind: 'end' })
    expect(resolve({ kind: 'history', page: 2 }, ended, firstStep)).toEqual({
      kind: 'history',
      page: 2,
    })
    expect(resolve(reading(3), ended, firstStep)).toEqual(reading(3))
  })

  it('opens a re-reading at a night and during a telling, and History for one not crossed', () => {
    const told: Route = { kind: 'past', crossing: 2, part: { kind: 'told' } }
    expect(resolve(told, crossed, firstStep)).toEqual(told)
    const tellingOn = runView(crew, { phase: 'telling', history: three, position: 3 })
    expect(resolve(told, tellingOn, firstStep)).toEqual(told)
    for (const run of [crossed, ended]) {
      expect(resolve(reading(4), run, firstStep)).toEqual({ kind: 'history', page: 1 })
    }
    expect(resolve(reading(1), night, firstStep)).toEqual({ kind: 'history', page: 1 })
  })
})

describe('the book’s order', () => {
  it('puts a re-reading just after its History spread, in step order, and the run end last', () => {
    // Five crossings: History page 3 holds the first, page 2 the second and third.
    const order: Route[] = [
      { kind: 'history', page: 3 },
      { kind: 'past', crossing: 1, part: { kind: 'step', n: 1 } },
      { kind: 'past', crossing: 1, part: { kind: 'step', n: 3 } },
      { kind: 'past', crossing: 1, part: { kind: 'told' } },
      { kind: 'history', page: 2 },
      { kind: 'past', crossing: 2, part: { kind: 'step', n: 2 } },
      { kind: 'past', crossing: 3, part: { kind: 'told' } },
      { kind: 'history', page: 1 },
      { kind: 'past', crossing: 5, part: { kind: 'step', n: 1 } },
      { kind: 'challenge' },
      { kind: 'crew', id: 'selma' },
      { kind: 'items' },
      { kind: 'rites' },
      { kind: 'end' },
    ]
    const ranks = order.map((route) => rank(route, 5))
    expect(ranks.every((r, i) => i === 0 || r >= ranks[i - 1])).toBe(true)
    // a re-reading turns forward from its History spread, and back to it
    const from = { kind: 'history', page: 2 } as const
    expect(rank(order[5], 5)).toBeGreaterThan(rank(from, 5))
    expect(rank(order[7], 5)).toBeGreaterThan(rank(order[6], 5))
  })

  it('puts a re-reading under History and the run end under its own tab', () => {
    expect(tabOf({ kind: 'past', crossing: 1, part: { kind: 'told' } })).toBe('history')
    expect(tabOf({ kind: 'end' })).toBe('end')
  })

  it('draws a re-reading as it is, told whole', () => {
    const route: Route = { kind: 'past', crossing: 1, part: { kind: 'step', n: 3 } }
    expect(drawn(route, initialPlayback)).toEqual(route)
  })

  it('ranks History, Challenge, the steps, the told page, Crew, Items, Rites, then the run end', () => {
    const order: Route[] = [
      { kind: 'history', page: 2 },
      { kind: 'history', page: 1 },
      { kind: 'challenge' },
      { kind: 'step', n: 1 },
      { kind: 'step', n: 2 },
      { kind: 'step', n: 3 },
      { kind: 'told' },
      { kind: 'crew', id: 'halima' },
      { kind: 'items' },
      { kind: 'rites' },
      { kind: 'end' },
    ]
    const ranks = order.map((route) => rank(route, 3))
    expect(ranks.every((r, i) => i === 0 || r > ranks[i - 1])).toBe(true)
  })

  it('gives every crew member the one place of the Crew spread', () => {
    const places = ['halima', 'selma', 'nour', 'nobody'].map((id) => rank({ kind: 'crew', id }, 3))
    expect(new Set(places).size).toBe(1)
  })

  it('turns forward to Crew from the telling and back to it from Items, whichever member is open', () => {
    for (const id of ['halima', 'selma']) {
      const member: Route = { kind: 'crew', id }
      expect(direction({ kind: 'told' }, member, night)).toBe(1)
      expect(direction({ kind: 'items' }, member, night)).toBe(-1)
      expect(direction(member, { kind: 'rites' }, night)).toBe(1)
    }
  })

  it('puts the steps and the told page under Challenge, the crew under Crew, and Items and Rites under their own', () => {
    expect(tabOf({ kind: 'history', page: 2 })).toBe('history')
    expect(tabOf({ kind: 'step', n: 2 })).toBe('challenge')
    expect(tabOf({ kind: 'told' })).toBe('challenge')
    expect(tabOf({ kind: 'crew', id: 'musa' })).toBe('crew')
    expect(tabOf({ kind: 'items' })).toBe('items')
    expect(tabOf({ kind: 'rites' })).toBe('rites')
  })
})

describe('the spread a route draws on', () => {
  const others = ROUTES.filter((route) => route.kind !== 'crew')

  it('draws every crew member on one Crew spread, apart from every other spread', () => {
    const keys = ['halima', 'musa', 'selma'].map((id) => spreadKey({ kind: 'crew', id }))
    expect(new Set(keys).size).toBe(1)
    expect(others.map(spreadKey)).not.toContain(keys[0])
  })

  it('draws every other route on a spread of its own, keyed by its hash', () => {
    for (const route of others) expect(spreadKey(route)).toBe(toHash(route))
  })
})
