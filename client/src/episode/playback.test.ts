import { describe, expect, it } from 'vitest'

import type { Aftermath, BeatEvent, PastPart, RunView, TellingEvent, ToldEvent } from '../api/types'
import { beginsAgain, fromParts, initialPlayback, playback, type Playback } from './playback'

function beat(turn: number, line: string): PastPart {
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
const aftermath: Aftermath = {
  epilogue: 'They go on.',
  picture: 'challenge.seven-ropes.main',
  debrief: [{ member: 'halima', line: 'The rope held.' }],
  reveal: { parts: [], hook: null, deciding: [] },
}
const told: ToldEvent = { ...aftermath, run }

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
    expect(ended.told).toEqual(aftermath)
    const failed = play([{ name: 'untold', data: { failure: 'refusal', run } }])
    expect(failed.status).toBe('untold')
    expect(failed.untold?.failure).toBe('refusal')
    expect(failed.told).toBeNull()
  })

  it('keeps the run after the telling apart from its aftermath, told or untold', () => {
    expect(initialPlayback.after).toBeNull()
    expect(play([{ name: 'told', data: told }]).after).toBe(run)
    expect(play([{ name: 'untold', data: { failure: 'refusal', run } }]).after).toBe(run)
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

describe('fromParts', () => {
  const lost = { name: 'A rope gone', kind: 'lost', grave: false, target: 'musa' } as const
  const parts: PastPart[] = [
    { name: 'step', data: { turn: 1, title: 'One' } },
    beat(1, 'a'),
    beat(1, 'b'),
    { name: 'step-end', data: { turn: 1, consequence: lost } },
    { name: 'step', data: { turn: 2, title: 'Two' } },
    beat(2, 'c'),
    { name: 'step-end', data: { turn: 2, consequence: null } },
    { name: 'step', data: { turn: 3, title: 'Three' } },
    beat(3, 'd'),
    { name: 'step-end', data: { turn: 3, consequence: null } },
  ]

  it('reads a past episode as the live telling built it, told whole, with no run after it', () => {
    const past = fromParts(parts, aftermath)
    expect(past).toEqual({ ...play([...parts, { name: 'told', data: told }]), after: null })
    expect(past.status).toBe('told')
    expect(past.told).toEqual(aftermath)
    expect(past.steps.map((step) => [step.title, step.beats.length, step.ended])).toEqual([
      ['One', 2, true],
      ['Two', 1, true],
      ['Three', 1, true],
    ])
    expect(past.steps[0].consequence).toEqual(lost)
    expect(beginsAgain(past)).toBe(false)
  })
})
