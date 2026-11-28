import { describe, expect, it } from 'vitest'

import type { Catalogue, CrewMember } from '../api/types'
import { names } from '../book/names'
import { member, runView } from '../testing/fixtures'
import { holdersOf, holdingLine } from './holding'

function crewEntry(id: string, name: string): CrewMember {
  return { id, name, old_trade: '', history: '', picture: '', traits: [] }
}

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

  it('says the caravan has none when nobody carries it and none is spare', () => {
    expect(holdingLine({ carriers: [], spares: 0 }, named)).toBe('Not with the caravan')
  })
})
