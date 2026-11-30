import { describe, expect, it } from 'vitest'

import type { BeatEvent, TellingEvent } from '../api/types'
import { member, played, runView, step, stepEnd } from '../testing/fixtures'
import type { Slot } from './pack'
import type { Playback } from './playback'
import {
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
  return { read, waiting: false, leaves: {}, ...change }
}

const advance = (telling: Telling, n: number): ReaderAction => ({ type: 'advance', at: telling, step: n })
const arrive = (telling: Telling, n: number): ReaderAction => ({ type: 'arrive', at: telling, step: n })
const tellAll = (telling: Telling, n: number): ReaderAction => ({ type: 'tell-all', at: telling, step: n })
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
    expect(shownOf(reading(3), ended, 1)).toMatchObject({ beats: 1, ending: false, unshown: 0 })
    expect(nextMove(reading(1), ended, 1)).toEqual({ kind: 'wait' })
  })

  it('counts the placed beats not yet shown, and shows nothing of a step not yet opened', () => {
    expect(shownOf(reading(1), allPlaced, 1).unshown).toBe(1)
    expect(shownOf(reading(1), streaming, 2)).toEqual({
      beats: 0,
      ending: false,
      leaf: 1,
      leaves: 1,
      unshown: 0,
    })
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

  it('remembers a tap while its beat is not placed, and only one', () => {
    const tapped = reader(reading(1), advance(streaming, 1))
    expect(tapped).toEqual(reading(1, { waiting: true }))
    expect(reader(tapped, advance(streaming, 1))).toBe(tapped)
  })

  it('consumes a remembered tap once the next beat is placed, and changes nothing on arrival without one', () => {
    const tapped = reading(1, { waiting: true })
    expect(reader(tapped, arrive(streaming, 1))).toBe(tapped)
    const placed = at(streaming.playback, { 1: onLeaves(1, 1) })
    expect(reader(tapped, arrive(placed, 1))).toEqual(reading(2))
    // A tap ahead of the stream: the beat streams after it, then is placed.
    const ahead = at(played([step(1), beat(1, 'a')]), { 1: onLeaves(1) })
    const still = reader(tapped, arrive(ahead, 1))
    expect(still).toBe(tapped)
    expect(reader(still, arrive(placed, 1))).toEqual(reading(2))
    const untapped = reading(1)
    expect(reader(untapped, arrive(placed, 1))).toBe(untapped)
  })

  it("shows the telling's first beat on its own once placed, and every other beat on a tap", () => {
    expect(reader(initialReader, arrive(at(played([]), {}), 1))).toBe(initialReader)
    expect(reader(initialReader, arrive(at(streaming.playback, {}), 1))).toBe(initialReader)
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
    expect(reader(reading(3, { waiting: true }), advance(allPlaced, 1))).toEqual(whole)
  })

  it('turns from the last step to the told page only once told, and remembers the tap before', () => {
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
    const tapped = reader(end, advance(telling, 3))
    expect(tapped).toEqual(reading(6, { waiting: true }))
    expect(nextMove(end, ended, 3)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    expect(reader(tapped, arrive(ended, 3))).toEqual(end)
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

  it('turns back one leaf on Earlier, never before the first, forgetting a remembered tap', () => {
    const tapped = reading(3, { leaves: { 1: 2 }, waiting: true })
    expect(reader(tapped, leafBack(spread, 1))).toEqual(reading(3, { leaves: { 1: 1 } }))
    const first = reading(3)
    expect(reader(first, leafBack(spread, 1))).toBe(first)
    // A leaf past the step's last, as after a resize, counts as its last.
    const beyond = reading(3, { leaves: { 1: 5 } })
    expect(shownOf(beyond, spread, 1).leaf).toBe(2)
    expect(reader(beyond, leafBack(spread, 1))).toEqual(reading(3, { leaves: { 1: 1 } }))
  })

  it('shows every placed part of the step on show with Tell it all, and nothing of the next', () => {
    const all = reader(reading(1, { waiting: true }), tellAll(allPlaced, 1))
    expect(all).toEqual(reading(3))
    expect(shownOf(all, allPlaced, 1)).toMatchObject({ beats: 2, ending: true, unshown: 0 })
    expect(shownOf(all, allPlaced, 2).beats).toBe(0)
    // Only what is placed: the ending waits for every beat.
    const ended = at(played([step(1), beat(1, 'a'), beat(1, 'b'), stepEnd(1, lost)]), {
      1: onLeaves(1),
    })
    expect(reader(reading(0), tellAll(ended, 1))).toEqual(reading(1))
    // Never takes back what is shown.
    const further = reading(5)
    expect(reader(further, tellAll(allPlaced, 1))).toBe(further)
  })

  it('keeps the leaf open on Tell it all', () => {
    const all = reader(reading(1), tellAll(spread, 1))
    expect(all).toEqual(reading(3))
    expect(shownOf(all, spread, 1)).toMatchObject({ beats: 3, leaf: 1 })
  })

  it('shows the steps before a step opened whole, and its first beat with it', () => {
    const opened = reader(reading(1, { waiting: true }), openStep(allPlaced, 2))
    expect(opened).toEqual(reading(4))
    expect(shownOf(opened, allPlaced, 1)).toMatchObject({ beats: 2, ending: true })
    expect(shownOf(opened, allPlaced, 2)).toMatchObject({ beats: 1, ending: false })
    expect(reader(reading(0, { waiting: true }), openStep(allPlaced, 1))).toEqual(reading(1))
  })

  it("owes an opened step's first beat while it is not placed, and shows it once placed", () => {
    const opening = at(played([...firstTwo.slice(0, 5)]), { 1: onLeaves(1, 1) })
    const owed = reader(reading(1), openStep(opening, 2))
    expect(owed).toEqual(reading(3, { waiting: true }))
    expect(reader(owed, arrive(allPlaced, 2))).toEqual(reading(4))
    expect(reader(initialReader, openStep(at(played([]), {}), 1))).toBe(initialReader)
  })

  it("keeps the reader's place on opening a step whose first beat was shown", () => {
    const further = reading(5)
    expect(reader(further, openStep(allPlaced, 1))).toBe(further)
    expect(reader(reading(5, { waiting: true }), openStep(allPlaced, 1))).toEqual(further)
  })

  it('shows everything placed once untold, a tap turning the leaf, then to the told page', () => {
    const state = reading(1)
    expect(shownOf(state, failed, 1)).toMatchObject({ beats: 2, ending: true, unshown: 0 })
    expect(shownOf(state, failed, 2)).toMatchObject({ beats: 1, ending: false })
    expect(nextMove(state, failed, 2)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    expect(nextMove(state, failed, 1)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    const wide = at(failed.playback, { 1: onLeaves(1, 2), 2: onLeaves(1) })
    expect(nextMove(state, wide, 1)).toEqual({ kind: 'leaf', leaf: 2, reveals: false })
    expect(reader(state, tellAll(failed, 1))).toBe(state)
  })

  it('does nothing on a step an untold telling never opened', () => {
    const state = reading(1)
    expect(nextMove(state, failed, 3)).toEqual({ kind: 'none' })
    expect(reader(state, advance(failed, 3))).toBe(state)
    expect(reader(reading(1, { waiting: true }), advance(failed, 3))).toEqual(state)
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
    expect(shownOf(wholeReader, past, 1)).toEqual({
      beats: 3,
      ending: true,
      leaf: 1,
      leaves: 2,
      unshown: 0,
    })
    const second = reader(wholeReader, advance(past, 1))
    expect(second).toEqual({ ...wholeReader, leaves: { 1: 2 } })
    expect(nextMove(second, past, 1)).toEqual({ kind: 'turn', to: { kind: 'step', n: 2 } })
    expect(reader(second, advance(past, 1))).toBe(second)
    expect(nextMove(wholeReader, past, 3)).toEqual({ kind: 'turn', to: { kind: 'told' } })
    expect(reader(wholeReader, tellAll(past, 1))).toBe(wholeReader)
    expect(reader(wholeReader, openStep(past, 2))).toBe(wholeReader)
    expect(reader({ ...wholeReader, waiting: true }, openStep(past, 2))).toEqual(wholeReader)
  })
})

describe('cueOf', () => {
  it('offers Go on where a tap shows or turns within the step, Read on where it turns the page', () => {
    expect(cueOf(reading(1), allPlaced, 1)).toBe('go-on')
    expect(cueOf(reading(2), spread, 1)).toBe('go-on')
    expect(cueOf(reading(3), allPlaced, 1)).toBe('read-on')
    expect(cueOf(reading(1), failed, 3)).toBeNull()
  })

  it('says a tap is waiting only once one is remembered', () => {
    expect(cueOf(reading(1), streaming, 1)).toBe('go-on')
    expect(cueOf(reading(1, { waiting: true }), streaming, 1)).toBe('waiting')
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
  it('gives the step on show as its pages draw it: the shown beats\' slots, the leaf and the cue', () => {
    expect(viewOf(reading(2, { waiting: true }), spread, 1)).toEqual({
      step: 1,
      slots: onLeaves(1, 1),
      ending: false,
      leaf: 1,
      leaves: 2,
      cue: 'go-on',
      tellAll: true,
    })
    expect(viewOf(reading(3), allPlaced, 1)).toMatchObject({ slots: onLeaves(1, 1), ending: true, cue: 'read-on', tellAll: false })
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
    expect(sameView(view, { ...view, tellAll: !view.tellAll })).toBe(false)
    expect(sameView(view, { ...view, slots: onLeaves(1) })).toBe(false)
    expect(sameView(view, { ...view, slots: [{ leaf: 1, side: 'l' }, { leaf: 1, side: 'r' }] })).toBe(false)
  })
})
