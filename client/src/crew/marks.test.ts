import { describe, expect, it } from 'vitest'

import type { Trait } from '../api/types'
import { member } from '../testing/fixtures'
import { giftsMark, marks, onSlip } from './marks'

const trait = (id: string): Trait => ({ id, name: `${id} name`, gift: `${id} gift`, cost: `${id} cost` })

describe('onSlip', () => {
  it('writes a gift, the wound and a lone scar out on slips, but a scar beside a wound on its chip', () => {
    const scarred = { ...member('selma'), scars: [trait('scar')] }
    const alone = marks([trait('a')], scarred)
    expect(alone.map((mark) => onSlip(mark, alone))).toEqual([true, true])
    const hurt = { ...member('selma', null, 'wounded'), scars: [trait('scar')] }
    const both = marks([trait('a')], hurt)
    expect(both.map((mark) => [mark.kind, onSlip(mark, both)])).toEqual([
      ['Gift', true],
      ['Wound', true],
      ['Scar', false],
    ])
    const many = marks([], { ...scarred, scars: [trait('x'), trait('y')] })
    expect(many.map((mark) => onSlip(mark, many))).toEqual([false])
  })
})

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

describe('giftsMark', () => {
  const pictured = (...ids: string[]) => (one: Trait) => ids.includes(one.id)

  it('shows the first gift with a picture and reads every gift, in order', () => {
    const mark = giftsMark([trait('a'), trait('b'), trait('c')], pictured('b', 'c'))
    expect(mark?.face).toBe('b')
    expect(mark?.entries.map((entry) => [entry.kind, entry.name, entry.line, entry.cost, entry.trait])).toEqual([
      ['Gift', 'a name', 'a gift', 'a cost', 'a'],
      ['Gift', 'b name', 'b gift', 'b cost', 'b'],
      ['Gift', 'c name', 'c gift', 'c cost', 'c'],
    ])
  })

  it('counts the gifts beyond the one it shows, pictured or not', () => {
    expect(giftsMark([trait('a'), trait('b')], pictured('a', 'b'))?.more).toBe(1)
    expect(giftsMark([trait('a'), trait('b'), trait('c')], pictured('c'))?.more).toBe(2)
    expect(giftsMark([trait('a')], pictured('a'))?.more).toBe(0)
  })

  it('is nothing where no gift has a picture, as the row of badges draws none', () => {
    expect(giftsMark([trait('a'), trait('b')], pictured())).toBeNull()
    expect(giftsMark([], pictured())).toBeNull()
  })
})
