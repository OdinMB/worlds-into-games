import { describe, expect, it } from 'vitest'

import type { Job, Member, Night, RunView } from '../api/types'
import {
  canAsk,
  exchangeOptions,
  onJob,
  patientsFor,
  tendPayments,
  whyNot,
  workersFor,
} from './night'

function member(id: string, item: string | null, status: Member['status'] = 'fresh'): Member {
  const wounds = status === 'wounded' ? [{ id: 'torn-sole', name: 'Torn Sole', cost: '' }] : []
  return { member: id, status, item, wounds, scars: [], lost_at: status === 'lost' ? 0 : null }
}

const tonight: Night = {
  settlement: false,
  slots: 2,
  jobs_left: 2,
  job_change: 0,
  waivers_left: 0,
  asked: null,
  jobs: [],
  closed: false,
}

function run(night: Partial<Night> = {}, spares: string[] = ['salt-cake', 'salt-cake']): RunView {
  return {
    id: 'r',
    phase: 'night',
    position: 0,
    road_length: 8,
    settlements: [3, 6],
    crew: [
      member('halima', 'hem-needle'),
      member('musa', 'blue-beads', 'wounded'),
      member('daoud', null),
      member('selma', 'clay-lamp', 'wounded'),
      member('nour', 'tally-cord', 'lost'),
    ],
    spares,
    next: {
      index: 0,
      challenge: { id: 'c', name: 'C', kind: 'place', picture: 'p', opening: '', signs: [], stakes: '' },
      conditions: [],
      rumours: [],
      face_up: [],
      face_down: [
        { slot: 'asks', label: 'What it asks' },
        { slot: 'forbids', label: 'What it forbids' },
        { slot: 'third', label: 'The third' },
      ],
      clues: [],
    },
    night: { ...tonight, ...night },
    history: [],
    end: null,
  }
}

const scout = (who: string): Job => ({ kind: 'scout', member: who, part: 'asks', patient: null, item: null })
const ids = (members: Member[]) => members.map((m) => m.member)

describe('the night', () => {
  it('says why a member may not work a job tonight, or nothing when they may', () => {
    expect(whyNot(run(), 'halima', 'scout')).toBeNull()
    expect(whyNot(run(), 'halima', 'tend')).toBeNull()
    expect(whyNot(run(), 'musa', 'tend')).toBeNull()
    expect(whyNot(run({ jobs: [scout('halima')], jobs_left: 1 }), 'halima', 'tend')).toBe(
      'on a job',
    )
    expect(whyNot(run(), 'musa', 'scout')).toBe('wounded')
    expect(whyNot(run({ closed: true }), 'halima', 'scout')).toBe('night over')
    expect(whyNot(run({ jobs_left: 0 }), 'halima', 'scout')).toBe('no job left')
    expect(whyNot(run(), 'nour', 'scout')).toBe('stayed behind')
    const allUp = run()
    if (allUp.next) allUp.next.face_down = []
    expect(whyNot(allUp, 'halima', 'scout')).toBe('nothing to scout')
    expect(whyNot(run({}, []), 'halima', 'tend')).toBe('nothing to pay with')
    const unhurt = run()
    unhurt.crew = unhurt.crew.map((m) => ({ ...m, wounds: [] }))
    expect(whyNot(unhurt, 'halima', 'tend')).toBe('nothing to tend')
  })

  it('offers only walking members not yet on a job, and never the wounded for a Scout', () => {
    expect(ids(workersFor(run(), 'scout'))).toEqual(['halima', 'daoud'])
    const busy = run({ jobs: [scout('halima')], jobs_left: 1 })
    expect(ids(workersFor(busy, 'scout'))).toEqual(['daoud'])
    expect(onJob(busy, 'halima')).toBe(true)
    expect(onJob(busy, 'daoud')).toBe(false)
  })

  it('offers no worker once the slots are filled or nothing is left face-down', () => {
    expect(workersFor(run({ jobs_left: 0 }), 'scout')).toEqual([])
    expect(workersFor(run({ jobs_left: 0 }), 'tend')).toEqual([])
    const allUp = run()
    if (allUp.next) allUp.next.face_down = []
    expect(workersFor(allUp, 'scout')).toEqual([])
  })

  it('lets the whole tend any wounded walker, and the wounded tend only themselves', () => {
    expect(ids(workersFor(run(), 'tend'))).toEqual(['halima', 'musa', 'daoud', 'selma'])
    expect(ids(patientsFor(run(), 'halima'))).toEqual(['musa', 'selma'])
    expect(ids(patientsFor(run(), 'musa'))).toEqual(['musa'])
  })

  it('pays a Tend from the spares, or waives the item while a good word is left', () => {
    expect(tendPayments(run())).toEqual(['salt-cake'])
    expect(tendPayments(run({ waivers_left: 1 }))).toEqual([null])
    expect(tendPayments(run({}, []))).toEqual([])
    expect(workersFor(run({}, []), 'tend')).toEqual([])
  })

  it('asks once a night, and only while a part is face-down', () => {
    expect(canAsk(run())).toBe(true)
    expect(canAsk(run({ asked: 'halima' }))).toBe(false)
    const allUp = run()
    if (allUp.next) allUp.next.face_down = []
    expect(canAsk(allUp)).toBe(false)
  })

  it('offers no job and no ask once the crew have set out, but still an exchange', () => {
    const closed = run({ closed: true })
    expect(workersFor(closed, 'scout')).toEqual([])
    expect(workersFor(closed, 'tend')).toEqual([])
    expect(canAsk(closed)).toBe(false)
    expect(exchangeOptions(closed, 'halima')).toEqual(exchangeOptions(run(), 'halima'))
  })

  it('offers each spare, each other walker’s item, and putting one’s own down', () => {
    expect(exchangeOptions(run(), 'halima')).toEqual([
      { kind: 'spare', item: 'salt-cake' },
      { kind: 'swap', item: 'blue-beads', holder: 'musa' },
      { kind: 'swap', item: 'clay-lamp', holder: 'selma' },
      { kind: 'down', item: null },
    ])
    expect(exchangeOptions(run(), 'daoud').map((option) => option.kind)).toEqual([
      'spare',
      'swap',
      'swap',
      'swap',
    ])
    expect(exchangeOptions(run(), 'nour')).toEqual([])
  })

  it('takes an item both spare and held from the spares, and never offers one already held', () => {
    const view = run({}, ['blue-beads', 'hem-needle'])
    expect(exchangeOptions(view, 'halima')).toEqual([
      { kind: 'spare', item: 'blue-beads' },
      { kind: 'swap', item: 'clay-lamp', holder: 'selma' },
      { kind: 'down', item: null },
    ])
  })
})
