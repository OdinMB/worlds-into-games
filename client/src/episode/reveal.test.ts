import { describe, expect, it } from 'vitest'

import type { BeatEvent, TellingEvent } from '../api/types'
import { member, played, runView, step, stepEnd } from '../testing/fixtures'
import type { Slot } from './pack'
import type { Playback } from './playback'
import {
  allAtOnce,
  cueOf,
  initialReader,
  leafTurn,
  nextMove,
  reader,
  sameView,
  shownOf,
  viewOf,
  wholeReader,
  type Reader,
  type ReaderAction,
  type Telling,
} from './reveal'

function beat(turn: number, line: string): TellingEvent {
  const data: BeatEvent = {
    turn,
    actor: 'halima',
    action: 'steps up',
    target: null,
    item: null,
    lights: [],
    line,
    pictures: ['crew.halima'],
    close_up: null,
  }
  return { name: 'beat', data }
}

const run = runView([member('halima')])
const told: TellingEvent = { name: 'told', data: { epilogue: '', picture: '', debrief: [], run } }
const untold: TellingEvent = { name: 'untold', data: { failure: 'refusal', run } }
const lost = { name: 'A rope gone', kind: 'lost', grave: false, target: null } as const

/** A step's placed beats, one slot per leaf named; which side does not matter to the reader. */
function onLeaves(...leaves: number[]): Slot[] {
  return leaves.map((leaf): Slot => ({ leaf, side: 'l' }))
}

function at(playback: Playback, slots: Telling['slots']): Telling {
  return { playback, slots }
}

function reading(read: number, change: Partial<Reader> = {}): Reader {
  return { read, owed: false, leaves: {}, ...change }
}

const advance = (telling: Telling, n: number): ReaderAction => ({ type: 'advance', at: telling, step: n })
const arrive = (telling: Telling, n: number): ReaderAction => ({ type: 'arrive', at: telling, step: n })
const openStep = (telling: Telling, n: number): ReaderAction => ({ type: 'open-step', at: telling, step: n })
const leafBack = (telling: Telling, n: number): ReaderAction => ({ type: 'leaf-back', at: telling, step: n })

// Step 1: two beats and a consequence; step 2: one beat and the quiet slip. Every beat placed.
const firstTwo = [step(1), beat(1, 'a'), beat(1, 'b'), stepEnd(1, lost), step(2), beat(2, 'c')]
const twoSteps = played([...firstTwo, stepEnd(2)])
const allPlaced = at(twoSteps, { 1: onLeaves(1, 1), 2: onLeaves(1) })

// One step streaming two beats, of which only the first is placed.
const streaming = at(played([step(1), beat(1, 'a'), beat(1, 'b')]), { 1: onLeaves(1) })

// One step of three beats, the third placed on a second leaf.
const spread = at(played([step(1), beat(1, 'a'), beat(1, 'b'), beat(1, 'c')]), {
  1: onLeaves(1, 1, 2),
})

// A telling that failed during its second step.
const failed = at(played([...firstTwo, untold]), { 1: onLeaves(1, 1), 2: onLeaves(1) })

describe('shownOf', () => {
  it("reads a telling as each step's beats, then its ending, the quiet slip ending a step without a consequence", () => {
    const parts = [0, 1, 2, 3, 4, 5].map((read) => {
      const one = shownOf(reading(read), allPlaced, 1)
      const two = shownOf(reading(read), allPlaced, 2)
      return [one.beats, one.ending, two.beats, two.ending]
    })
    expect(parts).toEqual([
      [0, false, 0, false],
      [1, false, 0, false],
      [2, false, 0, false],
      [2, true, 0, false],
      [2, true, 1, false],
      [2, true, 1, true],
    ])
  })

  it('shows no streamed beat before it is placed, nor the ending before every beat is', () => {
    const ended = at(played([step(1), beat(1, 'a'), beat(1, 'b'), stepEnd(1, lost)]), {
      1: onLeaves(1),
    })
    expect(shownOf(reading(3), ended, 1)).toMatchObject({ beats: 1, ending: false })
    expect(nextMove(reading(1), ended, 1)).toEqual({ kind: 'wait' })
  })

  it('shows nothing of a step not yet opened', () => {
    expect(shownOf(reading(1), streaming, 2)).toEqual({ beats: 0, ending: false, leaf: 1, leaves: 1 })
  })
})

describe('reader', () => {
  it('reveals the next placed part on a tap, the ending a part of its own', () => {
    const second = reader(reading(1), advance(allPlaced, 1))
    expect(second).toEqual(reading(2))
    expect(shownOf(second, allPlaced, 1)).toMatchObject({ beats: 2, ending: false })
    const ending = reader(second, advance(allPlaced, 1))
    expect(ending).toEqual(reading(3))
    expect(shownOf(ending, allPlaced, 1)).toMatchObject({ beats: 2, ending: true })
  })

  it('changes nothing on a tap while the next beat is not placed, the teller going on at the foot', () => {
    const state = reading(1)
    expect(reader(state, advance(streaming, 1))).toBe(state)
    expect(cueOf(state, streaming, 1)).toBe('loading')
  })

  it('shows a beat that arrives after a tap only on the next tap', () => {
    const state = reading(1)
    const tapped = reader(state, advance(streaming, 1))
    const placed = at(streaming.playback, { 1: onLeaves(1, 1) })
    expect(reader(tapped, arrive(placed, 1))).toBe(tapped)
    expect(shownOf(tapped, placed, 1).beats).toBe(1)
    expect(cueOf(tapped, placed, 1)).toBe('go-on')
    expect(reader(tapped, advance(placed, 1))).toEqual(reading(2))
    // A tap ahead of the stream: the beat streams after it, then is placed, and neither shows it.
    const ahead = at(played([step(1), beat(1, 'a')]), { 1: onLeaves(1) })
    expect(reader(state, advance(ahead, 1))).toBe(state)
    expect(reader(state, arrive(ahead, 1))).toBe(state)
    expect(reader(state, arrive(placed, 1))).toBe(state)
  })

  it("shows the telling's first beat on its own once placed, a tap before it doing nothing, and every other beat on a tap", () => {
    expect(reader(initialReader, arrive(at(played([]), {}), 1))).toBe(initialReader)
    const early = at(streaming.playback, {})
    expect(reader(initialReader, arrive(early, 1))).toBe(initialReader)
    expect(reader(initialReader, advance(early, 1))).toBe(initialReader)
    expect(cueOf(initialReader, early, 1)).toBe('loading')
    const first = reader(initialReader, arrive(streaming, 1))
    expect(first).toEqual(reading(1))
    const both = at(streaming.playback, { 1: onLeaves(1, 1) })
    expect(reader(first, arrive(both, 1))).toBe(first)
    expect(reader(first, advance(both, 1))).toEqual(reading(2))
  })

  it('turns to the next step on a tap once the step is shown whole', () => {
    const whole = reading(3)
    expect(nextMove(whole, allPlaced, 1)).toEqual({ kind: 'turn', to: { kind: 'step', n: 2 } })
    expect(reader(whole, advance(allPlaced, 1))).toBe(whole)
  })

  it('does nothing on a tap at the last step shown whole until told, then turns to the told page', () => {
    const three = [
      step(1),
      beat(1, 'a'),
      stepEnd(1),
      step(2),
      beat(2, 'b'),
      stepEnd(2),
      step(3),
      beat(3, 'c'),
      stepEnd(3),
    ]
    const slots = { 1: onLeaves(1), 2: onLeaves(1), 3: onLeaves(1) }
    const telling = at(played(three), slots)
    const ended = at(played([...three, told]), slots)
    const end = reading(6)
    expect(nextMove(end, telling, 3)).toEqual({ kind: 'wait' })
    expect(cueOf(end, telling, 3)).toBe('loading')
    expect(reader(end, advance(telling, 3))).toBe(end)
    expect(reader(end, arrive(ended, 3))).toBe(end)
    expect(nextMove(end, ended, 3)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    expect(cueOf(end, ended, 3)).toBe('read-on')
  })

  it('waits on a step the telling has not opened yet', () => {
    expect(nextMove(reading(1), streaming, 2)).toEqual({ kind: 'wait' })
  })

  it('turns to a later leaf with the beat a tap reveals there', () => {
    const state = reading(2)
    expect(shownOf(state, spread, 1)).toMatchObject({ beats: 2, leaf: 1, leaves: 2 })
    expect(nextMove(state, spread, 1)).toEqual({ kind: 'leaf', leaf: 2, reveals: true })
    const turned = reader(state, advance(spread, 1))
    expect(turned).toEqual(reading(3, { leaves: { 1: 2 } }))
    expect(shownOf(turned, spread, 1)).toMatchObject({ beats: 3, leaf: 2 })
  })

  it('goes forward over what is shown, revealing nothing, after Earlier', () => {
    const onSecond = reading(3, { leaves: { 1: 2 } })
    const back = reader(onSecond, leafBack(spread, 1))
    expect(back).toEqual(reading(3, { leaves: { 1: 1 } }))
    expect(shownOf(back, spread, 1)).toMatchObject({ beats: 3, leaf: 1 })
    expect(nextMove(back, spread, 1)).toEqual({ kind: 'leaf', leaf: 2, reveals: false })
    expect(reader(back, advance(spread, 1))).toEqual(onSecond)
  })

  it('turns back one leaf on Earlier, never before the first, owing nothing after', () => {
    const owing = reading(3, { leaves: { 1: 2 }, owed: true })
    expect(reader(owing, leafBack(spread, 1))).toEqual(reading(3, { leaves: { 1: 1 } }))
    const first = reading(3)
    expect(reader(first, leafBack(spread, 1))).toBe(first)
    // A leaf past the step's last, as after a resize, counts as its last.
    const beyond = reading(3, { leaves: { 1: 5 } })
    expect(shownOf(beyond, spread, 1).leaf).toBe(2)
    expect(reader(beyond, leafBack(spread, 1))).toEqual(reading(3, { leaves: { 1: 1 } }))
  })

  it('shows the steps before a step opened whole, and its first beat with it', () => {
    const opened = reader(reading(1, { owed: true }), openStep(allPlaced, 2))
    expect(opened).toEqual(reading(4))
    expect(shownOf(opened, allPlaced, 1)).toMatchObject({ beats: 2, ending: true })
    expect(shownOf(opened, allPlaced, 2)).toMatchObject({ beats: 1, ending: false })
    expect(reader(reading(0, { owed: true }), openStep(allPlaced, 1))).toEqual(reading(1))
  })

  it("owes an opened step's first beat while it is not placed, and shows it on its own once placed", () => {
    const opening = at(played([...firstTwo.slice(0, 5)]), { 1: onLeaves(1, 1) })
    const owing = reader(reading(1), openStep(opening, 2))
    expect(owing).toEqual(reading(3, { owed: true }))
    expect(cueOf(owing, opening, 2)).toBe('loading')
    expect(reader(owing, advance(opening, 2))).toBe(owing)
    expect(reader(owing, arrive(allPlaced, 2))).toEqual(reading(4))
    expect(reader(initialReader, openStep(at(played([]), {}), 1))).toBe(initialReader)
  })

  it("keeps the reader's place on opening a step whose first beat was shown", () => {
    const further = reading(5)
    expect(reader(further, openStep(allPlaced, 1))).toBe(further)
    expect(reader(reading(5, { owed: true }), openStep(allPlaced, 1))).toEqual(further)
  })

  it('shows everything placed once untold, a tap turning the leaf, then to the told page', () => {
    const state = reading(1)
    expect(shownOf(state, failed, 1)).toMatchObject({ beats: 2, ending: true })
    expect(shownOf(state, failed, 2)).toMatchObject({ beats: 1, ending: false })
    expect(nextMove(state, failed, 2)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    expect(nextMove(state, failed, 1)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    const wide = at(failed.playback, { 1: onLeaves(1, 2), 2: onLeaves(1) })
    expect(nextMove(state, wide, 1)).toEqual({ kind: 'leaf', leaf: 2, reveals: false })
  })

  it('does nothing on a step an untold telling never opened', () => {
    const state = reading(1)
    expect(nextMove(state, failed, 3)).toEqual({ kind: 'none' })
    expect(reader(state, advance(failed, 3))).toBe(state)
    expect(reader(reading(1, { owed: true }), advance(failed, 3))).toEqual(state)
  })

  it("shows a re-reading whole, its taps turning only its leaves, then its pages", () => {
    const past = at(
      played([
        step(1),
        beat(1, 'a'),
        beat(1, 'b'),
        beat(1, 'c'),
        stepEnd(1, lost),
        step(2),
        beat(2, 'd'),
        stepEnd(2),
        step(3),
        beat(3, 'e'),
        stepEnd(3),
        told,
      ]),
      { 1: onLeaves(1, 1, 2), 2: onLeaves(1), 3: onLeaves(1) },
    )
    expect(shownOf(wholeReader, past, 1)).toEqual({ beats: 3, ending: true, leaf: 1, leaves: 2 })
    const second = reader(wholeReader, advance(past, 1))
    expect(second).toEqual({ ...wholeReader, leaves: { 1: 2 } })
    expect(nextMove(second, past, 1)).toEqual({ kind: 'turn', to: { kind: 'step', n: 2 } })
    expect(reader(second, advance(past, 1))).toBe(second)
    expect(nextMove(wholeReader, past, 3)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    expect(reader(wholeReader, openStep(past, 2))).toBe(wholeReader)
    expect(reader({ ...wholeReader, owed: true }, openStep(past, 2))).toEqual(wholeReader)
  })
})

describe('allAtOnce', () => {
  it('shows every placed beat as it is placed, and the ending once the step has ended with every beat placed', () => {
    const whole = allAtOnce(initialReader)
    expect(whole).toEqual(wholeReader)
    const unplaced = at(streaming.playback, {})
    expect(shownOf(whole, unplaced, 1)).toMatchObject({ beats: 0, ending: false })
    expect(shownOf(whole, streaming, 1)).toMatchObject({ beats: 1, ending: false })
    const both = at(streaming.playback, { 1: onLeaves(1, 1) })
    expect(shownOf(whole, both, 1)).toMatchObject({ beats: 2, ending: false })
    expect(reader(whole, arrive(both, 1))).toBe(whole)
    const ended = played([step(1), beat(1, 'a'), beat(1, 'b'), stepEnd(1, lost)])
    expect(shownOf(whole, at(ended, { 1: onLeaves(1) }), 1)).toMatchObject({ beats: 1, ending: false })
    expect(shownOf(whole, at(ended, { 1: onLeaves(1, 1) }), 1)).toMatchObject({ beats: 2, ending: true })
  })

  it('turns to a later leaf on a tap without a reveal, then to where Read on leads, waiting while there is nowhere yet', () => {
    const whole = allAtOnce(reading(2))
    expect(shownOf(whole, spread, 1)).toMatchObject({ beats: 3, leaf: 1, leaves: 2 })
    expect(nextMove(whole, spread, 1)).toEqual({ kind: 'leaf', leaf: 2, reveals: false })
    expect(cueOf(whole, spread, 1)).toBe('go-on')
    const second = reader(whole, advance(spread, 1))
    expect(second).toEqual({ ...whole, leaves: { 1: 2 } })
    // The step is still being told: nowhere to turn yet.
    expect(nextMove(second, spread, 1)).toEqual({ kind: 'wait' })
    expect(cueOf(second, spread, 1)).toBe('loading')
    expect(reader(second, advance(spread, 1))).toBe(second)
    const ended = at(played([step(1), beat(1, 'a'), beat(1, 'b'), beat(1, 'c'), stepEnd(1)]), spread.slots)
    expect(nextMove(second, ended, 1)).toEqual({ kind: 'turn', to: { kind: 'step', n: 2 } })
    expect(cueOf(second, ended, 1)).toBe('read-on')
  })

  it('waits on a tap until the step’s ending may show, never turning past an unplaced last beat', () => {
    const ended = played([step(1), beat(1, 'a'), beat(1, 'b'), stepEnd(1, lost)])
    const lastUnplaced = at(ended, { 1: onLeaves(1) })
    expect(nextMove(wholeReader, lastUnplaced, 1)).toEqual({ kind: 'wait' })
    expect(cueOf(wholeReader, lastUnplaced, 1)).toBe('loading')
    expect(reader(wholeReader, advance(lastUnplaced, 1))).toBe(wholeReader)
    const placed = at(ended, { 1: onLeaves(1, 1) })
    expect(nextMove(wholeReader, placed, 1)).toEqual({ kind: 'turn', to: { kind: 'step', n: 2 } })
  })

  it('keeps the leaf open when the reader is made whole on a later leaf', () => {
    const onSecond = reading(3, { leaves: { 1: 2 } })
    const whole = allAtOnce(onSecond)
    expect(whole).toEqual({ read: Infinity, owed: false, leaves: { 1: 2 } })
    expect(shownOf(whole, spread, 1)).toMatchObject({ beats: 3, leaf: 2 })
  })

  it('returns a reader already whole as it is', () => {
    expect(allAtOnce(wholeReader)).toBe(wholeReader)
    const turned = { ...wholeReader, leaves: { 1: 2 } }
    expect(allAtOnce(turned)).toBe(turned)
  })
})

describe('cueOf', () => {
  it('offers Go on where a tap shows or turns within the step, Read on where it turns the page', () => {
    expect(cueOf(reading(1), allPlaced, 1)).toBe('go-on')
    expect(cueOf(reading(2), spread, 1)).toBe('go-on')
    expect(cueOf(reading(3), allPlaced, 1)).toBe('read-on')
    expect(cueOf(reading(1), failed, 3)).toBeNull()
  })

  it('says the teller goes on wherever a tap has nothing to show yet', () => {
    expect(cueOf(reading(1), streaming, 1)).toBe('loading')
    expect(cueOf(reading(1, { owed: true }), streaming, 1)).toBe('loading')
    expect(cueOf(reading(1), streaming, 2)).toBe('loading')
  })
})

describe('leafTurn', () => {
  it('turns forward to a higher leaf of one route, back to a lower, and defers between routes', () => {
    expect(leafTurn({ key: '#step-2', leaf: 1 }, { key: '#step-2', leaf: 2 })).toBe(true)
    expect(leafTurn({ key: '#step-2', leaf: 2 }, { key: '#step-2', leaf: 1 })).toBe(false)
    expect(leafTurn({ key: '#step-2', leaf: 1 }, { key: '#step-2', leaf: 1 })).toBeNull()
    expect(leafTurn({ key: '#step-1', leaf: 2 }, { key: '#step-2', leaf: 1 })).toBeNull()
  })
})

describe('viewOf', () => {
  it("gives the step on show as its pages draw it: the shown beats' slots, the leaf and the cue", () => {
    expect(viewOf(reading(2), spread, 1)).toEqual({
      step: 1,
      slots: onLeaves(1, 1),
      ending: false,
      leaf: 1,
      leaves: 2,
      cue: 'go-on',
      waits: false,
    })
    expect(viewOf(reading(3), allPlaced, 1)).toMatchObject({ slots: onLeaves(1, 1), ending: true, cue: 'read-on' })
    expect(viewOf(reading(1), streaming, 1)).toMatchObject({ slots: onLeaves(1), cue: 'loading' })
  })
})

describe('sameView', () => {
  const view = viewOf(reading(2), spread, 1)

  it('holds two snapshots that draw the same the same, whatever their identity', () => {
    expect(sameView(view, viewOf(reading(2), spread, 1))).toBe(true)
    expect(sameView(null, null)).toBe(true)
  })

  it('tells apart snapshots that differ in any part a page draws', () => {
    expect(sameView(view, null)).toBe(false)
    expect(sameView(view, { ...view, step: 2 })).toBe(false)
    expect(sameView(view, { ...view, ending: true })).toBe(false)
    expect(sameView(view, { ...view, leaf: 2 })).toBe(false)
    expect(sameView(view, { ...view, leaves: 3 })).toBe(false)
    expect(sameView(view, { ...view, cue: 'read-on' })).toBe(false)
    expect(sameView(view, { ...view, cue: 'loading' })).toBe(false)
    expect(sameView(view, { ...view, waits: true })).toBe(false)
    expect(sameView(view, { ...view, slots: onLeaves(1) })).toBe(false)
    expect(sameView(view, { ...view, slots: [{ leaf: 1, side: 'l' }, { leaf: 1, side: 'r' }] })).toBe(false)
  })
})
