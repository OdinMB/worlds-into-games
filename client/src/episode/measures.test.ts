import { describe, expect, it } from 'vitest'

import type { BeatEvent, TellingEvent } from '../api/types'
import { played, step } from '../testing/fixtures'
import { forgotten, measured, NO_MEASURES, packed, roomOf, type PageMeasures } from './measures'

function left(leaf: number, column: number, beats: Record<number, number[]> = {}): PageMeasures {
  return { side: 'l', leaf, column, swing: -9.5, gap: 8, beats }
}

function right(room: number): PageMeasures {
  return { side: 'r', room }
}

function beat(turn: number): TellingEvent {
  const data: BeatEvent = {
    turn,
    actor: 'halima',
    action: 'steps up',
    target: null,
    item: null,
    lights: [],
    line: 'a line',
    pictures: [],
    close_up: null,
  }
  return { name: 'beat', data }
}

const firstLeaf = measured(measured(NO_MEASURES, 'live', 1, left(1, 300.6)), 'live', 1, right(200.4))

describe('roomOf', () => {
  it('has no room for a step until both its columns are measured, then whole pixels', () => {
    expect(roomOf(measured(NO_MEASURES, 'live', 1, left(1, 300.6)), 'live', 1)).toBeNull()
    expect(roomOf(measured(NO_MEASURES, 'live', 1, right(200.4)), 'live', 1)).toBeNull()
    // the continuation leaf's room is inferred from the first's: a foot in place of the cartouche
    expect(roomOf(firstLeaf, 'live', 1)).toEqual({ first: 300, next: 291, right: 200, gap: 8 })
  })

  it('infers the first leaf\'s room from a continuation leaf measured alone', () => {
    const alone = measured(measured(NO_MEASURES, 'live', 1, left(2, 291.1)), 'live', 1, right(200))
    expect(roomOf(alone, 'live', 1)).toMatchObject({ first: 300, next: 291 })
  })

  it('keeps each kind of leaf\'s own measure over one inferred from the other kind', () => {
    const both = measured(firstLeaf, 'live', 1, left(2, 295.2))
    expect(roomOf(both, 'live', 1)).toMatchObject({ first: 300, next: 295 })
    // the first leaf measured again changes its own room, not the continuation's
    expect(roomOf(measured(both, 'live', 1, left(1, 302)), 'live', 1)).toMatchObject({ first: 302, next: 295 })
  })

  it('lends a step not yet measured the last room measured, in any episode', () => {
    expect(roomOf(firstLeaf, 'live', 2)).toEqual({ first: 300, next: 291, right: 200, gap: 8 })
    expect(roomOf(firstLeaf, 'past-1', 1)).toEqual({ first: 300, next: 291, right: 200, gap: 8 })
    expect(roomOf(NO_MEASURES, 'live', 1)).toBeNull()
  })
})

describe('measured', () => {
  it('is the very same store when a page measures nothing new', () => {
    const withBeats = measured(firstLeaf, 'live', 1, left(1, 300.6, { 1: [100, 120] }))
    expect(measured(withBeats, 'live', 1, left(1, 300.6, { 1: [100, 120] }))).toBe(withBeats)
    expect(measured(withBeats, 'live', 1, right(200.4))).toBe(withBeats)
    expect(measured(withBeats, 'live', 1, left(1, 300.6, { 1: [100, 121] }))).not.toBe(withBeats)
  })
})

describe('packed', () => {
  it('packs each step\'s measured beats into its room, and none of a step not yet measured', () => {
    const playback = played([step(1), beat(1), beat(1), beat(1), step(2), beat(2)])
    const store = measured(firstLeaf, 'live', 1, left(1, 300.6, { 1: [140, 140, 140] }))
    expect(packed(store, 'live', playback)).toEqual({
      1: [
        { leaf: 1, side: 'l' },
        { leaf: 1, side: 'l' },
        { leaf: 1, side: 'r' },
      ],
      2: [],
    })
  })

  it('places only the first beat of a step on borrowed room, the rest once its own room is measured', () => {
    // a key press during a turn: step 2's beats are measured by the probe, its columns not yet
    const playback = played([step(1), beat(1), step(2), beat(2), beat(2), beat(2)])
    const borrowed = measured(firstLeaf, 'live', 1, left(1, 300.6, { 1: [100], 2: [140, 140, 140] }))
    expect(packed(borrowed, 'live', playback)[2]).toEqual([{ leaf: 1, side: 'l' }])
    // its own room measured (a title that wraps to two lines leaves less), every beat placed there
    const own = measured(measured(borrowed, 'live', 2, left(1, 260)), 'live', 2, right(200))
    expect(packed(own, 'live', playback)[2]).toEqual([
      { leaf: 1, side: 'l' },
      { leaf: 1, side: 'r' },
      { leaf: 2, side: 'l' },
    ])
  })
})

describe('forgotten', () => {
  it('drops an episode\'s measures and keeps the last room for the next', () => {
    const store = measured(firstLeaf, 'live', 1, left(1, 300.6, { 1: [100] }))
    const after = forgotten(store, 'live')
    expect(packed(after, 'live', played([step(1), beat(1)]))).toEqual({ 1: [] })
    expect(roomOf(after, 'live', 1)).toEqual({ first: 300, next: 291, right: 200, gap: 8 })
    expect(forgotten(after, 'live')).toBe(after)
  })
})
