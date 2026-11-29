import { describe, expect, it } from 'vitest'

import type { Aftermath, Consequence, HistoryEntry, TellingEvent } from '../api/types'
import { entry, member, played, runView, step, stepEnd } from '../testing/fixtures'
import { crossingCount, crossingEntry, crossingOf } from './crossing'

const wounded: Consequence = { name: 'A torn sole', kind: 'lost', grave: false, target: 'musa' }
const water: Consequence = { name: 'Sweet water', kind: 'gained', grave: false, target: null }
const fallen: Consequence = { name: 'Gone into the dark', kind: 'lost', grave: true, target: 'halima' }

const aftermath: Aftermath = { epilogue: 'They go on.', picture: 'challenge.c.main', debrief: [] }

/** A telling of three steps, ending each with these consequences in turn. */
function threeSteps(...ends: (Consequence | null)[]): TellingEvent[] {
  return ends.flatMap((consequence, index) => [step(index + 1), stepEnd(index + 1, consequence)])
}

/** The told event, with the run after it holding these crossings in its History. */
function told(...history: HistoryEntry[]): TellingEvent {
  return { name: 'told', data: { ...aftermath, run: runView([member('musa')], { history }) } }
}

describe('crossingOf', () => {
  it('lists every step’s consequence in step order, skipping a step that ended with none', () => {
    const { steps } = played(threeSteps(wounded, null, water))
    expect(crossingOf(steps, null).lines).toEqual([wounded, water])
  })

  it('keeps each consequence’s target and whether it was grave', () => {
    const { steps } = played(threeSteps(water, fallen, wounded))
    const lines = crossingOf(steps, null).lines
    expect(lines.map((line) => [line.kind, line.grave, line.target])).toEqual([
      ['gained', false, null],
      ['lost', true, 'halima'],
      ['lost', false, 'musa'],
    ])
  })

  it('skips a step that has not ended yet', () => {
    const { steps } = played([...threeSteps(water, wounded), step(3)])
    expect(crossingOf(steps, null).lines).toEqual([water, wounded])
  })

  it('takes what was spent and who stayed behind from the crossing’s History entry', () => {
    const { steps } = played(threeSteps(null, null, fallen))
    const crossed = { ...entry(2), spent: ['Palm rope', 'Salt cake'], stayed_behind: ['halima'] }
    const crossing = crossingOf(steps, crossed)
    expect(crossing.spent).toEqual(['Palm rope', 'Salt cake'])
    expect(crossing.stayedBehind).toEqual(['halima'])
    expect(crossing.lines).toEqual([fallen])
  })

  it('has nothing spent and no one behind without a History entry', () => {
    const { steps } = played(threeSteps(wounded, null, null))
    expect(crossingOf(steps, null)).toEqual({ lines: [wounded], spent: [], stayedBehind: [] })
  })
})

describe('crossingEntry', () => {
  it('is the last History entry of the run after a told telling: the crossing just told', () => {
    const playback = played([...threeSteps(water, null, null), told(entry(0), entry(1), entry(2))])
    expect(crossingEntry(playback)).toEqual(entry(2))
  })

  it('is null after an untold telling, whose last History entry is an earlier crossing', () => {
    const run = runView([member('musa')], { history: [entry(0), entry(1)] })
    const playback = played([step(1), { name: 'untold', data: { failure: 'refusal', run } }])
    expect(playback.after?.history.at(-1)).toEqual(entry(1))
    expect(crossingEntry(playback)).toBeNull()
  })
})

describe('crossingCount', () => {
  const crossing = (lines: Consequence[], spent: string[] = [], stayedBehind: string[] = []) => ({
    lines,
    spent,
    stayedBehind,
  })

  it('counts what was gained and lost and who stayed behind, naming what was given up', () => {
    expect(crossingCount(crossing([water, wounded, fallen], ['Coil of Palm Rope'], ['halima']))).toBe(
      '1 gained · 2 lost · given up · 1 stayed behind',
    )
    expect(crossingCount(crossing([water, water]))).toBe('2 gained')
    expect(crossingCount(crossing([], [], ['musa', 'halima']))).toBe('2 stayed behind')
  })

  it('says so when nothing was gained or lost and no one stayed behind', () => {
    expect(crossingCount(crossing([]))).toBe('nothing gained or lost')
  })
})
