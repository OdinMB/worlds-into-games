import { describe, expect, it } from 'vitest'

import type { BeatEvent, Catalogue, TellingEvent } from '../api/types'
import { names } from '../book/names'
import { played, runView, step, threshold } from '../testing/fixtures'
import type { LiveTelling } from './liveTelling'
import { measured, NO_MEASURES, type Measures } from './measures'
import { READY } from './announce'
import { initialPlayback, type Playback } from './playback'
import { gathered, heldAtStart, type Held, type OnShow, type Render } from './useReader'

function beat(line: string): TellingEvent {
  const data: BeatEvent = {
    turn: 1,
    actor: 'halima',
    action: 'steps up',
    target: null,
    item: null,
    lights: [],
    line,
    pictures: [],
    close_up: null,
  }
  return { name: 'beat', data }
}

const catalogue: Catalogue = { crew: [], items: [], stances: [], rites: [], customs: [] }
const named = names(catalogue)
const challenge = threshold().challenge
/** The telling on show, before the teller begins again. */
const first: LiveTelling = { run: runView([]), restarts: 0 }

/** Step 1's room measured, each of its first `beats` beats 100px tall: all fit its left page. */
function roomFor(beats: number): Measures {
  const left = { side: 'l' as const, leaf: 1, column: 300, swing: -9, gap: 8, beats: { 1: Array(beats).fill(100) } }
  return measured(measured(NO_MEASURES, 'live', 1, left), 'live', 1, { side: 'r', room: 200 })
}

function onStepOne(playback: Playback): OnShow {
  return { key: 'live', playback, challenge, step: 1, route: (part) => part }
}

function render(playback: Playback, change: Partial<Render> = {}): Render {
  return { live: first, episode: onStepOne(playback), pace: 'one', hash: '#step-1', named, ...change }
}

/** `held` with step 1's beats measured, as the left page reports them once the wait is left. */
function measuring(held: Held, beats: number): Held {
  return { ...held, begun: true, measures: roomFor(beats) }
}

const two = played([step(1), beat('a'), beat('b')])
const three = played([step(1), beat('a'), beat('b'), beat('c')])

describe('the wait', () => {
  const opened = played([step(1)])
  const untold = played([{ name: 'untold', data: { failure: 'refusal', run: runView([]) } }])

  it('stays whatever arrives, offering Go on once the first beat has', () => {
    const before = gathered(heldAtStart(first), render(initialPlayback)).held
    expect(before.view).toMatchObject({ waits: true, cue: 'loading' })
    // the step's title alone is nothing to read yet
    const titled = gathered(before, render(opened)).held
    expect(titled.view).toMatchObject({ waits: true, cue: 'loading' })
    for (const pace of ['one', 'all'] as const) {
      const ready = gathered(titled, render(two, { pace })).held
      expect(ready.view).toMatchObject({ waits: true, cue: 'go-on', slots: [] })
      expect(gathered(ready, render(three, { pace })).held.view).toMatchObject({ waits: true, slots: [] })
    }
  })

  it('says to a screen reader that the story is ready, and nothing of the story', () => {
    const before = gathered(heldAtStart(first), render(initialPlayback)).held
    expect(before.said).toBe('')
    expect(gathered(before, render(two)).held.said).toBe(READY)
  })

  it('offers Go on for a telling that came to nothing', () => {
    expect(gathered(heldAtStart(first), render(untold)).held.view).toMatchObject({ waits: true, cue: 'go-on' })
  })

  it('comes back when the teller begins again', () => {
    const read = gathered(measuring(heldAtStart(first), 2), render(two)).held
    const live = { ...first, restarts: 1 }
    expect(gathered(read, render(initialPlayback, { live })).held.view).toMatchObject({ waits: true, cue: 'loading' })
  })

  it('is over for a reader on a later step, who may turn back to the first', () => {
    const second = gathered(heldAtStart(first), render(two, { episode: { ...onStepOne(two), step: 2 } })).held
    expect(second.view?.waits).toBe(false)
    expect(gathered(second, render(two)).held.view?.waits).toBe(false)
  })

  it('is not part of a re-reading', () => {
    const past = { ...onStepOne(two), key: 'past-1' }
    expect(gathered(heldAtStart(first), render(two, { episode: past })).held.view?.waits).toBe(false)
  })
})

describe('gathered', () => {
  it('shows a telling’s first beat on its own once the wait is left, one beat at a time', () => {
    const { held } = gathered(measuring(heldAtStart(first), 2), render(two))
    expect(held.view?.slots).toHaveLength(1)
    expect(held.said).toBe('halima: a')
  })

  it('applies All at once at once, every placed beat shown as soon as the pace is set', () => {
    const one = gathered(measuring(heldAtStart(first), 2), render(two)).held
    const { held } = gathered(one, render(two, { pace: 'all' }))
    expect(held.view?.slots).toHaveLength(2)
    expect(held.said).toBe('halima: b')
  })

  it('applies one beat at a time again only from the next telling, taking nothing shown back', () => {
    const whole = gathered(measuring(heldAtStart(first), 2), render(two, { pace: 'all' })).held
    // switched back while beats still stream: the telling on show stays whole
    const streaming = gathered(measuring(whole, 3), render(three)).held
    expect(streaming.view?.slots).toHaveLength(3)
    // the teller begins again: a new telling, read one beat at a time
    const retold = gathered(streaming, render(two, { live: { ...first, restarts: 1 } })).held
    expect(retold.view?.slots).toHaveLength(0)
    // the wait left again, its pages measure its beats: the first shows on its own, the second waits for a tap
    const measuredAgain = gathered(measuring(retold, 2), render(two, { live: { ...first, restarts: 1 } })).held
    expect(measuredAgain.view?.slots).toHaveLength(1)
  })

  it('is the very same state when a render finds nothing new', () => {
    const { held } = gathered(measuring(heldAtStart(first), 2), render(two))
    expect(gathered(held, render(two)).held).toBe(held)
  })
})
