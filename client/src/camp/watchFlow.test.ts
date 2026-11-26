import { describe, expect, it } from 'vitest'

import type { Job, RunView } from '../api/types'
import { member, runView, threshold, tonight } from '../testing/fixtures'
import { watchStep, withChoice, type WatchChoice, type WatchStep } from './watchFlow'

function run(change: Partial<RunView> = {}): RunView {
  return runView(
    [
      member('halima', 'hem-needle'),
      member('musa', 'blue-beads', 'wounded'),
      member('daoud'),
      member('selma', 'clay-lamp', 'wounded'),
      member('nour', 'tally-cord', 'lost'),
    ],
    { spares: ['salt-cake', 'salt-cake'], ...change },
  )
}

const scout = (who: string): Job => ({ kind: 'scout', member: who, part: 'asks', patient: null, item: null })

function picker(step: WatchStep) {
  if (!('picker' in step)) throw new Error(`expected a picker, got ${JSON.stringify(step)}`)
  return step.picker
}

function offered(step: WatchStep): [string, boolean][] {
  return picker(step).options.map((option) => {
    switch (option.choice) {
      case 'who':
        return [option.member, option.why === null]
      case 'part':
        return [option.part, true]
      case 'wound':
        return [`${option.patient}:${option.wound}`, true]
      case 'paid':
        return [option.item, true]
    }
  })
}

/** The flow walked by picking, at each picker, the option whose key is next in `keys`. */
function walk(view: RunView, kind: 'scout' | 'tend', keys: string[]): WatchStep {
  let chosen: WatchChoice = {}
  let step = watchStep(view, kind, chosen)
  for (const key of keys) {
    const options = picker(step).options
    const index = offered(step).findIndex(([k]) => k === key)
    if (index < 0) throw new Error(`${key} is not offered`)
    chosen = withChoice(chosen, options[index])
    step = watchStep(view, kind, chosen)
  }
  return step
}

describe('a Scout', () => {
  it('asks who, offering the wounded and those on a job but not letting them go', () => {
    const first = watchStep(run({ night: { ...tonight, jobs: [scout('daoud')], jobs_left: 1 } }), 'scout', {})
    expect(picker(first).choice).toBe('who')
    expect(offered(first)).toEqual([
      ['halima', true],
      ['musa', false],
      ['daoud', false],
      ['selma', false],
    ])
  })

  it('asks which part next, and sends the job', () => {
    const view = run()
    const part = walk(view, 'scout', ['halima'])
    expect(picker(part).choice).toBe('part')
    expect(offered(part).map(([key]) => key)).toEqual(['asks', 'forbids', 'third'])
    expect(walk(view, 'scout', ['halima', 'forbids'])).toEqual({
      request: { kind: 'scout', member: 'halima', part: 'forbids' },
    })
  })

  it('skips the part when only one is face-down', () => {
    const ahead = { ...threshold(), face_down: [{ slot: 'third' as const, label: 'The third' }] }
    expect(walk(run({ next: ahead }), 'scout', ['daoud'])).toEqual({
      request: { kind: 'scout', member: 'daoud', part: 'third' },
    })
  })
})

describe('a Tend', () => {
  it('asks who, then whose wound, then sends the job paid with the one kind of spare', () => {
    const view = run()
    expect(offered(watchStep(view, 'tend', {}))).toEqual([
      ['halima', true],
      ['musa', true],
      ['daoud', true],
      ['selma', true],
    ])
    const wound = walk(view, 'tend', ['halima'])
    expect(picker(wound).choice).toBe('wound')
    expect(offered(wound).map(([key]) => key)).toEqual(['musa:musa-wound', 'selma:selma-wound'])
    expect(walk(view, 'tend', ['halima', 'selma:selma-wound'])).toEqual({
      request: { kind: 'tend', member: 'halima', patient: 'selma', wound: 'selma-wound', item: 'salt-cake' },
    })
  })

  it('offers a wounded worker only their own wound, and skips the choice', () => {
    expect(walk(run(), 'tend', ['musa'])).toEqual({
      request: { kind: 'tend', member: 'musa', patient: 'musa', wound: 'musa-wound', item: 'salt-cake' },
    })
  })

  it('asks what it is paid with when two kinds of spare are left', () => {
    const view = run({ spares: ['salt-cake', 'tally-cord'] })
    const paid = walk(view, 'tend', ['musa'])
    expect(picker(paid).choice).toBe('paid')
    expect(offered(paid).map(([key]) => key)).toEqual(['salt-cake', 'tally-cord'])
    expect(walk(view, 'tend', ['musa', 'tally-cord'])).toEqual({
      request: { kind: 'tend', member: 'musa', patient: 'musa', wound: 'musa-wound', item: 'tally-cord' },
    })
  })

  it('asks nothing to pay while a good word waives the item', () => {
    const view = run({ night: { ...tonight, waivers_left: 1 }, spares: ['salt-cake', 'tally-cord'] })
    expect(walk(view, 'tend', ['musa'])).toEqual({
      request: { kind: 'tend', member: 'musa', patient: 'musa', wound: 'musa-wound', item: null },
    })
  })
})

describe('a choice no longer offered', () => {
  it('sends the flow back to that choice', () => {
    const view = run({ spares: ['salt-cake', 'tally-cord'] })
    expect(picker(watchStep(view, 'scout', { who: 'musa' })).choice).toBe('who')
    expect(picker(watchStep(view, 'tend', { who: 'nour' })).choice).toBe('who')
    const faceUp = run({ next: { ...threshold(), face_down: [{ slot: 'asks', label: 'What it asks' }, { slot: 'forbids', label: 'What it forbids' }] } })
    expect(picker(watchStep(faceUp, 'scout', { who: 'halima', part: 'third' })).choice).toBe('part')
    expect(
      picker(watchStep(view, 'tend', { who: 'halima', wound: { patient: 'daoud', wound: 'x' } })).choice,
    ).toBe('wound')
    expect(
      picker(
        watchStep(view, 'tend', {
          who: 'halima',
          wound: { patient: 'musa', wound: 'musa-wound' },
          paid: 'clay-lamp',
        }),
      ).choice,
    ).toBe('paid')
  })
})
