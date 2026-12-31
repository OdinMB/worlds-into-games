import { describe, expect, it } from 'vitest'

import type { TellingEvent } from '../api/types'
import type { BookData } from '../book/bookData'
import type { Route } from '../book/route'
import type { Spread } from '../book/spread'
import { initialPlayback, type Playback } from '../episode/playback'
import type { ReaderView } from '../episode/reveal'
import { played, runView, step, stepEnd } from '../testing/fixtures'
import { momentsOf, nothingHeard, type Heard } from './moments'

const lost = { name: 'A rope gone', kind: 'lost', grave: false, target: null } as const
const gained = { name: 'Sweet water', kind: 'gained', grave: false, target: null } as const

const road = runView([]) as BookData['run']
const telling = { ...road, phase: 'telling' } as BookData['run']

function spread(route: Route, change: Partial<BookData> = {}, view: Partial<ReaderView> | null = null): Spread {
  const book = { run: road, playback: initialPlayback, ...change } as BookData
  return { book, route, view: view && { step: 1, slots: [], ending: false, leaf: 1, leaves: 1, cue: null, waits: false, ...view } }
}

/** The spread of step `n` with its ending shown, or as `view` changes it. */
function stepSpread(n: number, playback: Playback, view: Partial<ReaderView> = {}, run = telling): Spread {
  return spread({ kind: 'step', n }, { run, playback }, { step: n, ending: true, ...view })
}

/** The kinds of what sounds as these spreads land one after the other, null where nothing does. */
function sounds(spreads: Spread[]): (string | null)[] {
  let heard: Heard = nothingHeard
  return spreads.map((next) => {
    const moment = momentsOf(heard, next)
    heard = moment.heard
    return moment.effect?.kind ?? null
  })
}

const retold: TellingEvent = { name: 'retold', data: {} } as TellingEvent
const twoSteps = played([step(1), stepEnd(1, lost), step(2), stepEnd(2, gained)])

describe('a consequence', () => {
  it('sounds as its card is tapped open, once', () => {
    const waiting = stepSpread(1, twoSteps, { ending: false })
    const open = stepSpread(1, twoSteps)
    expect(sounds([waiting, open, open])).toEqual([null, 'lost', null])
  })

  it('sounds on the leaf that shows it, which may be a later one', () => {
    const first = stepSpread(1, twoSteps, { leaf: 1, leaves: 2 })
    const last = stepSpread(1, twoSteps, { leaf: 2, leaves: 2 })
    expect(sounds([first, last, first, last])).toEqual([null, 'lost', null, null])
  })

  it('sounds for each step, and is silent when gone back to', () => {
    expect(sounds([stepSpread(1, twoSteps), stepSpread(2, twoSteps), stepSpread(1, twoSteps)])).toEqual([
      'lost',
      'gained',
      null,
    ])
  })

  it('sounds once gone back to where its page was passed over before it had landed', () => {
    expect(sounds([stepSpread(2, twoSteps), stepSpread(1, twoSteps)])).toEqual(['gained', 'lost'])
  })

  it('sounds again once the teller has begun again', () => {
    const again = played([step(1), stepEnd(1, lost), retold, step(1), stepEnd(1, gained)])
    expect(sounds([stepSpread(1, twoSteps), stepSpread(1, again)])).toEqual(['lost', 'gained'])
  })

  it('sounds again in a new Set out at the same threshold, after an untold one', () => {
    const next = { ...telling }
    expect(sounds([stepSpread(1, twoSteps), stepSpread(1, twoSteps, {}, next)])).toEqual(['lost', 'lost'])
  })

  it('is silent where there is none, once the threshold is untold, and in a re-reading', () => {
    const none = played([step(1), stepEnd(1)])
    const untold: Playback = { ...twoSteps, status: 'untold', untold: { failure: 'lost' } }
    const past: Route = { kind: 'past', crossing: 1, part: { kind: 'step', n: 1 } }
    const reread = spread(past, { playback: twoSteps }, { ending: true })
    expect(sounds([stepSpread(1, none), stepSpread(1, untold), reread])).toEqual([null, null, null])
  })
})

describe('an encounter', () => {
  const challenge: Route = { kind: 'challenge' }

  it('sounds as its threshold first lies open, and not again after an untold telling', () => {
    const untoldAfter = { ...road }
    expect(sounds([spread(challenge), spread({ kind: 'items' }), spread(challenge), spread(challenge, { run: untoldAfter })])).toEqual([
      'encounter',
      null,
      null,
      null,
    ])
  })

  it("sounds for each threshold, and for another run's", () => {
    const next = { ...road, position: 1 }
    const other = { ...road, id: '1'.repeat(32) }
    expect(sounds([spread(challenge), spread(challenge, { run: next }), spread(challenge, { run: other })])).toEqual([
      'encounter',
      'encounter',
      'encounter',
    ])
    expect(momentsOf(nothingHeard, spread(challenge)).effect).toEqual({ kind: 'encounter', challenge: 'c' })
  })
})
