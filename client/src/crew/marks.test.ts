import { describe, expect, it } from 'vitest'

import type { Trait } from '../api/types'
import { member } from '../testing/fixtures'
import { marks } from './marks'

const trait = (id: string): Trait => ({ id, name: `${id} name`, gift: `${id} gift`, cost: `${id} cost` })

describe('marks', () => {
  it('gives each gift, the wound and a lone scar a chip of its own, in that order', () => {
    const walker = { ...member('selma', null, 'wounded'), scars: [trait('scar')] }
    const shown = marks([trait('a'), trait('b')], walker)
    expect(shown.map((mark) => [mark.kind, mark.name, mark.more])).toEqual([
      ['Gift', 'a name', 0],
      ['Gift', 'b name', 0],
      ['Wound', "selma's wound", 0],
      ['Scar', 'scar name', 0],
    ])
    expect(shown[0].entries).toEqual([
      { kind: 'Gift', name: 'a name', line: 'a gift', cost: 'a cost', trait: 'a' },
    ])
    expect(shown[2].entries).toEqual([{ kind: 'Wound', name: "selma's wound", line: '' }])
  })

  it('names the trait behind a gift, for its picture, and none behind a wound or a scar', () => {
    const walker = { ...member('selma', null, 'wounded'), scars: [trait('scar')] }
    const entries = marks([trait('a')], walker).flatMap((mark) => mark.entries)
    expect(entries.map((entry) => [entry.kind, entry.trait])).toEqual([
      ['Gift', 'a'],
      ['Wound', undefined],
      ['Scar', undefined],
    ])
  })

  it('gathers two or more scars on one chip, which reads every one of them', () => {
    const walker = { ...member('halima'), scars: [trait('x'), trait('y'), trait('z')] }
    const shown = marks([trait('a')], walker)
    expect(shown).toHaveLength(2)
    expect([shown[1].kind, shown[1].name, shown[1].more]).toEqual(['Scars', 'x name', 2])
    expect(shown[1].entries.map((entry) => [entry.kind, entry.name, entry.cost])).toEqual([
      ['Scar', 'x name', 'x cost'],
      ['Scar', 'y name', 'y cost'],
      ['Scar', 'z name', 'z cost'],
    ])
  })

  it('shows only the gifts for a member the run no longer has', () => {
    expect(marks([trait('a')], undefined).map((mark) => mark.kind)).toEqual(['Gift'])
  })
})
