import { describe, expect, it } from 'vitest'

import type { TellingEvent } from '../api/types'
import { initialPlayback } from '../episode/playback'
import {
  atRest,
  entry,
  member,
  played,
  restingPlace,
  runView,
  step,
  stepEnd,
} from '../testing/fixtures'
import {
  direction,
  drawn,
  onward,
  parseHash,
  rank,
  resolve,
  spreadKey,
  tabOf,
  tabsFor,
  toHash,
  type Asked,
  type EpisodeRoute,
  type Route,
} from './route'

const crew = [member('halima'), member('musa'), member('nour', null, 'lost'), member('selma')]
const road = runView(crew)
const telling = runView(crew, { phase: 'telling' })
const CREW: Asked = { kind: 'crew', id: null }
const REST: Route = { kind: 'rest' }
const CHALLENGE: Route = { kind: 'challenge' }
const SETTINGS: Route = { kind: 'settings' }
const firstStep: EpisodeRoute = { kind: 'step', n: 1 }
const told: TellingEvent = {
  name: 'told',
  data: {
    epilogue: '',
    picture: '',
    debrief: [],
    run: road,
  },
}

const ROUTES: Route[] = [
  { kind: 'challenge' },
  { kind: 'rest' },
  { kind: 'items' },
  { kind: 'rites' },
  { kind: 'settings' },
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

  it('names the spreads by their tab: the crew with no member named yet, the items, the rites, the resting place', () => {
    expect(parseHash('#crew')).toEqual(CREW)
    expect(parseHash('#items')).toEqual({ kind: 'items' })
    expect(parseHash('#rites')).toEqual({ kind: 'rites' })
    expect(parseHash('#rest')).toEqual(REST)
  })

  it('reads and writes Settings as #settings', () => {
    expect(parseHash('#settings')).toEqual(SETTINGS)
    expect(toHash(SETTINGS)).toBe('#settings')
  })

  it('knows no other hash, an old Camp link among them', () => {
    for (const hash of ['', '#', '#nowhere', '#camp', '#step-0', '#step-x', '#history-0', '#crew-', '#rest-1']) {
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

  it('opens Challenge on the road for no hash, an unknown one, a step or the told page, and the run end', () => {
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
      expect(resolve(route, road, second)).toEqual(CHALLENGE)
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

describe('resolve, at a resting place', () => {
  const resting = atRest(crew)
  const closed = atRest(crew, { rest: restingPlace({ closed: true }) })
  const second: EpisodeRoute = { kind: 'step', n: 2 }

  it('opens the resting place while its visit is open, on the road and during a telling', () => {
    expect(resolve(REST, resting, firstStep)).toEqual(REST)
    expect(resolve(REST, { ...resting, phase: 'telling' }, firstStep)).toEqual(REST)
  })

  it('opens what an ask with no spread of its own opens once the visit is closed or with none', () => {
    expect(resolve(REST, closed, second)).toEqual(CHALLENGE)
    expect(resolve(REST, road, second)).toEqual(CHALLENGE)
    expect(resolve(REST, telling, second)).toEqual(second)
  })

  it('opens the resting place where the told threshold left the reader, and Challenge when asked', () => {
    // The road goes on from the told page onto a run standing at an open visit.
    for (const asked of [null, { kind: 'told' }, { kind: 'step', n: 3 }, { kind: 'end' }] as (Asked | null)[]) {
      expect(resolve(asked, resting, second)).toEqual(REST)
    }
    expect(resolve({ kind: 'challenge' }, resting, second)).toEqual(CHALLENGE)
    expect(resolve({ kind: 'told' }, closed, second)).toEqual(CHALLENGE)
  })

  it('opens the run end for the resting place once the run has ended', () => {
    const ended = runView(crew, { phase: 'ended', next: null, end: { reason: 'arrived', at: 7 } })
    expect(resolve(REST, ended, firstStep)).toEqual({ kind: 'end' })
  })
})

describe('where the road going on opens', () => {
  it('opens the open resting place, else Challenge, and the run end once the run has ended', () => {
    expect(onward(atRest(crew))).toEqual(REST)
    expect(onward(road)).toEqual(CHALLENGE)
    // Setting out again after an untold threshold: the visit is closed.
    expect(onward(atRest(crew, { rest: restingPlace({ closed: true }) }))).toEqual(CHALLENGE)
    const ended = runView(crew, { phase: 'ended', next: null, end: { reason: 'arrived', at: 7 } })
    expect(onward(ended)).toEqual({ kind: 'end' })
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
    const untold = played([{ name: 'untold', data: { failure: 'refusal', run: road } }])
    expect(drawn({ kind: 'told' }, untold)).toEqual({ kind: 'told' })
  })

  it('draws any other spread as it is', () => {
    expect(drawn({ kind: 'items' }, initialPlayback)).toEqual({ kind: 'items' })
    expect(drawn(REST, initialPlayback)).toEqual(REST)
  })
})

describe('resolve, beyond the episode', () => {
  it('opens a walking member as asked', () => {
    expect(resolve({ kind: 'crew', id: 'musa' }, road, firstStep)).toEqual({
      kind: 'crew',
      id: 'musa',
    })
  })

  it('opens the first walking member in camp-line order for Crew with no member named', () => {
    expect(resolve(CREW, road, firstStep)).toEqual({ kind: 'crew', id: 'halima' })
    const firstStayedBehind = runView([member('nour', null, 'lost'), member('musa'), member('selma')])
    expect(resolve(CREW, firstStayedBehind, firstStep)).toEqual({ kind: 'crew', id: 'musa' })
  })

  it('opens a member who stayed behind as asked, and the first walking member for one not in the crew', () => {
    expect(resolve({ kind: 'crew', id: 'nour' }, road, firstStep)).toEqual({ kind: 'crew', id: 'nour' })
    expect(resolve({ kind: 'crew', id: 'nobody' }, road, firstStep)).toEqual({ kind: 'crew', id: 'halima' })
  })

  it('opens Crew, Items and Rites on the road and during a telling', () => {
    const asked: Route[] = [{ kind: 'crew', id: 'selma' }, { kind: 'items' }, { kind: 'rites' }]
    for (const route of asked) {
      expect(resolve(route, road, firstStep)).toEqual(route)
      expect(resolve(route, telling, firstStep)).toEqual(route)
    }
    expect(resolve(CREW, telling, firstStep)).toEqual({ kind: 'crew', id: 'halima' })
  })

  it('opens Settings while the run is open: on the road, during a telling and at a resting place', () => {
    expect(resolve(SETTINGS, road, firstStep)).toEqual(SETTINGS)
    expect(resolve(SETTINGS, telling, firstStep)).toEqual(SETTINGS)
    expect(resolve(SETTINGS, atRest(crew), firstStep)).toEqual(SETTINGS)
  })

  it('opens what an ask with no spread of its own opens when no one walks and no member is named', () => {
    const allBehind = [member('nour', null, 'lost'), member('idir', null, 'lost')]
    const second: EpisodeRoute = { kind: 'step', n: 2 }
    const asks: Asked[] = [CREW, { kind: 'crew', id: 'nobody' }]
    for (const asked of asks) {
      expect(resolve(asked, runView(allBehind), second)).toEqual(CHALLENGE)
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
    expect(resolve({ kind: 'history', page: 2 }, road, firstStep)).toEqual({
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
      SETTINGS,
      REST,
      { kind: 'end' },
    ]
    for (const route of asked) expect(resolve(route, ended, firstStep)).toEqual({ kind: 'end' })
    expect(resolve({ kind: 'history', page: 2 }, ended, firstStep)).toEqual({
      kind: 'history',
      page: 2,
    })
    expect(resolve(reading(3), ended, firstStep)).toEqual(reading(3))
  })

  it('opens a re-reading on the road and during a telling, and History for one not crossed', () => {
    const told: Route = { kind: 'past', crossing: 2, part: { kind: 'told' } }
    expect(resolve(told, crossed, firstStep)).toEqual(told)
    const tellingOn = runView(crew, { phase: 'telling', history: three, position: 3 })
    expect(resolve(told, tellingOn, firstStep)).toEqual(told)
    for (const run of [crossed, ended]) {
      expect(resolve(reading(4), run, firstStep)).toEqual({ kind: 'history', page: 1 })
    }
    expect(resolve(reading(1), road, firstStep)).toEqual({ kind: 'history', page: 1 })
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
      { kind: 'past', crossing: 5, part: { kind: 'told' } },
      { kind: 'rest' },
      { kind: 'challenge' },
      { kind: 'crew', id: 'selma' },
      { kind: 'items' },
      { kind: 'rites' },
      { kind: 'settings' },
      { kind: 'end' },
    ]
    const ranks = order.map((route) => rank(route, 5))
    expect(ranks.every((r, i) => i === 0 || r > ranks[i - 1])).toBe(true)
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

  it('ranks History, the resting place, Challenge, the steps, the told page, Crew, Items, Rites, Settings, then the run end', () => {
    const order: Route[] = [
      { kind: 'history', page: 2 },
      { kind: 'history', page: 1 },
      { kind: 'rest' },
      { kind: 'challenge' },
      { kind: 'step', n: 1 },
      { kind: 'step', n: 2 },
      { kind: 'step', n: 3 },
      { kind: 'told' },
      { kind: 'crew', id: 'halima' },
      { kind: 'items' },
      { kind: 'rites' },
      { kind: 'settings' },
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
      expect(direction({ kind: 'told' }, member, road)).toBe(1)
      expect(direction({ kind: 'items' }, member, road)).toBe(-1)
      expect(direction(member, { kind: 'rites' }, road)).toBe(1)
    }
  })

  it('turns forward from the told page to where the road goes on: Challenge, the resting place, the run end', () => {
    // The road going on is the story's next page, though Challenge and the resting place rank
    // before the told page; Set out again after an untold threshold turns the same way.
    expect(direction({ kind: 'told' }, CHALLENGE, road)).toBe(1)
    expect(direction({ kind: 'told' }, REST, atRest(crew))).toBe(1)
    expect(direction({ kind: 'told' }, { kind: 'end' }, road)).toBe(1)
  })

  it('turns forward from a step to Challenge: Set out again after an untold threshold stands in a step’s foot', () => {
    // A telling that fails often leaves no step told, so the reader presses Set out again on step
    // 1; during a telling Challenge opens the step itself, so a step only leaves for Challenge
    // when the road goes on.
    expect(direction({ kind: 'step', n: 1 }, CHALLENGE, road)).toBe(1)
    expect(direction({ kind: 'step', n: 3 }, CHALLENGE, road)).toBe(1)
  })

  it('follows the book’s order elsewhere: back from the told page or a step to History, forward from a re-reading to Challenge', () => {
    expect(direction({ kind: 'told' }, { kind: 'history', page: 1 }, road)).toBe(-1)
    expect(direction({ kind: 'past', crossing: 1, part: { kind: 'told' } }, CHALLENGE, road)).toBe(1)
    expect(direction({ kind: 'step', n: 2 }, { kind: 'history', page: 1 }, road)).toBe(-1)
  })

  it('turns forward from the resting place to Challenge, and back to it', () => {
    const resting = atRest(crew)
    expect(direction(REST, CHALLENGE, resting)).toBe(1)
    expect(direction(CHALLENGE, REST, resting)).toBe(-1)
    expect(direction({ kind: 'history', page: 1 }, REST, resting)).toBe(1)
  })

  it('puts the steps and the told page under Challenge, the crew under Crew, and the resting place, Items and Rites under their own', () => {
    expect(tabOf({ kind: 'history', page: 2 })).toBe('history')
    expect(tabOf({ kind: 'step', n: 2 })).toBe('challenge')
    expect(tabOf({ kind: 'told' })).toBe('challenge')
    expect(tabOf({ kind: 'crew', id: 'musa' })).toBe('crew')
    expect(tabOf({ kind: 'items' })).toBe('items')
    expect(tabOf({ kind: 'rites' })).toBe('rites')
    expect(tabOf(REST)).toBe('rest')
  })

  it('puts Settings under its own tab', () => {
    expect(tabOf(SETTINGS)).toBe('settings')
  })
})

describe('the tabs on show', () => {
  const ROAD_TABS = ['history', 'challenge', 'crew', 'items', 'rites', 'settings']

  it('shows the Rest tab between History and Challenge while the visit is open, during a telling too', () => {
    const resting = atRest(crew)
    expect(tabsFor(resting)).toEqual(['history', 'rest', 'challenge', 'crew', 'items', 'rites', 'settings'])
    expect(tabsFor({ ...resting, phase: 'telling' })).toEqual(tabsFor(resting))
  })

  it('shows Settings last on the road, during a telling too, and leaves it out once the run has ended', () => {
    expect(tabsFor(road).at(-1)).toBe('settings')
    expect(tabsFor(telling).at(-1)).toBe('settings')
    const ended = runView(crew, { phase: 'ended', next: null, end: { reason: 'arrived', at: 7 } })
    expect(tabsFor(ended)).not.toContain('settings')
  })

  it('shows no Rest tab away from a resting place or once its visit is closed', () => {
    expect(tabsFor(road)).toEqual(ROAD_TABS)
    expect(tabsFor(atRest(crew, { rest: restingPlace({ closed: true }) }))).toEqual(ROAD_TABS)
  })

  it('shows History and the run end once the run has ended', () => {
    const ended = runView(crew, { phase: 'ended', next: null, end: { reason: 'arrived', at: 7 } })
    expect(tabsFor(ended)).toEqual(['history', 'end'])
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
