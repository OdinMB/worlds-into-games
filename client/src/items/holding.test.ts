import { describe, expect, it } from 'vitest'

import type { Catalogue } from '../api/types'
import { names } from '../book/names'
import { atRest, crewEntry, member, restingPlace, runView } from '../testing/fixtures'
import { exchangeOption, exchangeOptions, holdersOf, holdingLine, paymentOptions, walking } from './holding'

const catalogue: Catalogue = {
  crew: [crewEntry('selma', 'Selma'), crewEntry('idir', 'Idir'), crewEntry('nour', 'Nour')],
  items: [],
  stances: [],
  rites: [],
  customs: [],
}
const named = names(catalogue)

describe('holdersOf', () => {
  it('counts the walking carriers in crew order and the spares, not who stayed behind', () => {
    const crew = [
      member('selma', 'palm-rope'),
      member('idir', 'tally-cord'),
      member('nour', 'palm-rope', 'lost'),
      member('halima', 'palm-rope', 'wounded'),
    ]
    const run = runView(crew, { spares: ['palm-rope', 'clay-lamp', 'palm-rope'] })
    expect(holdersOf(run, 'palm-rope')).toEqual({ carriers: ['selma', 'halima'], spares: 2 })
    expect(holdersOf(run, 'clay-lamp')).toEqual({ carriers: [], spares: 1 })
    expect(holdersOf(run, 'frame-drum')).toEqual({ carriers: [], spares: 0 })
  })
})

describe('walking', () => {
  it('keeps the crew in crew order, without who stayed behind', () => {
    const crew = [member('selma'), member('nour', null, 'lost'), member('musa', null, 'wounded')]
    expect(walking(runView(crew)).map((m) => m.member)).toEqual(['selma', 'musa'])
  })
})

describe('exchangeOptions', () => {
  const crew = [
    member('halima', 'hem-needle'),
    member('musa', 'blue-beads', 'wounded'),
    member('daoud', null),
    member('selma', 'clay-lamp', 'wounded'),
    member('nour', 'tally-cord', 'lost'),
  ]
  const run = runView(crew, { spares: ['salt-cake', 'salt-cake'] })

  it('offers each spare, each other walker’s item, and putting one’s own down', () => {
    expect(exchangeOptions(run, 'halima')).toEqual([
      { kind: 'spare', item: 'salt-cake' },
      { kind: 'swap', item: 'blue-beads', holder: 'musa' },
      { kind: 'swap', item: 'clay-lamp', holder: 'selma' },
      { kind: 'down', item: null },
    ])
    expect(exchangeOptions(run, 'daoud').map((option) => option.kind)).toEqual([
      'spare',
      'swap',
      'swap',
      'swap',
    ])
    expect(exchangeOptions(run, 'nour')).toEqual([])
  })

  it('takes an item both spare and held from the spares, and never offers one already held', () => {
    const view = runView(crew, { spares: ['blue-beads', 'hem-needle'] })
    expect(exchangeOptions(view, 'halima')).toEqual([
      { kind: 'spare', item: 'blue-beads' },
      { kind: 'swap', item: 'clay-lamp', holder: 'selma' },
      { kind: 'down', item: null },
    ])
  })

  it('offers the same at a resting place, open or closed, as away from one', () => {
    const open = atRest(crew, { spares: run.spares })
    const closed = atRest(crew, { spares: run.spares, rest: restingPlace({ closed: true }) })
    expect(exchangeOptions(open, 'halima')).toEqual(exchangeOptions(run, 'halima'))
    expect(exchangeOptions(closed, 'halima')).toEqual(exchangeOptions(run, 'halima'))
  })
})

describe('exchangeOption', () => {
  it('words a spare, a swap with its holder, and putting it down with the caller’s line', () => {
    const down = 'with the spares'
    expect(exchangeOption({ kind: 'spare', item: 'salt-cake' }, named, down)).toEqual({
      key: 'spare:salt-cake',
      label: 'salt-cake',
      sub: 'from the spares',
      item: 'salt-cake',
    })
    expect(exchangeOption({ kind: 'swap', item: 'clay-lamp', holder: 'selma' }, named, down)).toEqual({
      key: 'swap:clay-lamp',
      label: 'clay-lamp',
      sub: 'swap with Selma',
      item: 'clay-lamp',
    })
    expect(exchangeOption({ kind: 'down', item: null }, named, down)).toEqual({
      key: 'down',
      label: 'Put it down',
      sub: 'with the spares',
      item: null,
    })
  })
})

describe('paymentOptions', () => {
  it('lists each kind of spare once, then every walker’s carried item with its carrier', () => {
    const crew = [
      member('halima', 'hem-needle'),
      member('musa', 'salt-cake', 'wounded'),
      member('daoud', null),
      member('nour', 'tally-cord', 'lost'),
      member('selma', 'hem-needle'),
    ]
    const run = runView(crew, { spares: ['salt-cake', 'clay-lamp', 'salt-cake'] })
    expect(paymentOptions(run)).toEqual([
      { kind: 'spare', item: 'salt-cake' },
      { kind: 'spare', item: 'clay-lamp' },
      { kind: 'carried', item: 'hem-needle', carrier: 'halima' },
      { kind: 'carried', item: 'salt-cake', carrier: 'musa' },
      { kind: 'carried', item: 'hem-needle', carrier: 'selma' },
    ])
  })

  it('offers nothing when no spare lies and nobody walking carries anything', () => {
    const crew = [member('halima'), member('nour', 'tally-cord', 'lost')]
    expect(paymentOptions(runView(crew))).toEqual([])
  })
})

describe('holdingLine', () => {
  it('names one carrier, two joined by and, and three or more as a list ending in and', () => {
    expect(holdingLine({ carriers: ['selma'], spares: 0 }, named)).toBe('Carried by Selma')
    expect(holdingLine({ carriers: ['selma', 'idir'], spares: 0 }, named)).toBe(
      'Carried by Selma and Idir',
    )
    expect(holdingLine({ carriers: ['selma', 'idir', 'nour'], spares: 0 }, named)).toBe(
      'Carried by Selma, Idir and Nour',
    )
  })

  it('counts the spares, one without a figure', () => {
    expect(holdingLine({ carriers: [], spares: 1 }, named)).toBe('Spare')
    expect(holdingLine({ carriers: [], spares: 2 }, named)).toBe('2 spare')
  })

  it('joins the carriers and the spares', () => {
    expect(holdingLine({ carriers: ['selma'], spares: 1 }, named)).toBe('Carried by Selma · Spare')
  })
})
