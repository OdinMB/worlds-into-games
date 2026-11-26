import { describe, expect, it } from 'vitest'

import type { BeatEvent, RunView, TellingEvent, ToldEvent } from '../api/types'
import { beginsAgain, initialPlayback, playback, type Playback } from './playback'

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

const run = { id: 'r', phase: 'night' } as unknown as RunView
const told: ToldEvent = {
  epilogue: 'They go on.',
  picture: 'challenge.seven-ropes.main',
  debrief: [],
  reveal: { parts: [], hook: null, deciding: [] },
  run,
}

function play(events: TellingEvent[], from: Playback = initialPlayback): Playback {
  return events.reduce(playback, from)
}

describe('playback', () => {
  it('waits until the first part arrives', () => {
    expect(initialPlayback.status).toBe('waiting')
    expect(play([{ name: 'step', data: { turn: 1, title: 'At the lip' } }]).status).toBe(
      'telling',
    )
  })

  it('builds the steps in order, each with its beats and its consequence', () => {
    const consequence = { name: 'Sweet water', kind: 'gained', grave: false, target: null } as const
    const state = play([
      { name: 'step', data: { turn: 1, title: 'One' } },
      beat(1, 'a'),
      beat(1, 'b'),
      { name: 'step-end', data: { turn: 1, consequence } },
      { name: 'step', data: { turn: 2, title: 'Two' } },
      beat(2, 'c'),
    ])
    expect(state.steps.map((step) => step.title)).toEqual(['One', 'Two'])
    expect(state.steps[0].beats.map((b) => b.line)).toEqual(['a', 'b'])
    expect(state.steps[0].ended).toBe(true)
    expect(state.steps[0].consequence).toEqual(consequence)
    expect(state.steps[1].beats.map((b) => b.line)).toEqual(['c'])
    expect(state.steps[1].ended).toBe(false)
  })

  it('clears the steps on retold and counts the restart', () => {
    const state = play([
      { name: 'step', data: { turn: 1, title: 'One' } },
      beat(1, 'a'),
      { name: 'retold', data: {} },
    ])
    expect(state.steps).toEqual([])
    expect(state.restarts).toBe(1)
    expect(state.status).toBe('waiting')
  })

  it('ends with the aftermath when told, or with the failure when untold', () => {
    const ended = play([
      { name: 'step', data: { turn: 1, title: 'One' } },
      { name: 'told', data: told },
    ])
    expect(ended.status).toBe('told')
    expect(ended.told).toEqual(told)
    const failed = play([{ name: 'untold', data: { failure: 'refusal', run } }])
    expect(failed.status).toBe('untold')
    expect(failed.untold?.failure).toBe('refusal')
  })

  it('says the teller begins again only while a retold telling goes on', () => {
    const retold = play([
      { name: 'step', data: { turn: 1, title: 'One' } },
      { name: 'retold', data: {} },
    ])
    expect(beginsAgain(initialPlayback)).toBe(false)
    expect(beginsAgain(retold)).toBe(true)
    expect(beginsAgain(play([{ name: 'step', data: { turn: 1, title: 'Two' } }], retold))).toBe(
      true,
    )
    expect(beginsAgain(play([{ name: 'told', data: told }], retold))).toBe(true)
    // A retold attempt that was the last: the telling does not begin again, it ends untold.
    const untold = play([{ name: 'untold', data: { failure: 'invalid', run } }], retold)
    expect(beginsAgain(untold)).toBe(false)
  })

  it('ignores a beat for a step that never opened', () => {
    expect(play([beat(2, 'stray')]).steps).toEqual([])
  })
})
