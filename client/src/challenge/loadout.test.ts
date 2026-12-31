import { describe, expect, it } from 'vitest'

import type { Catalogue, Member, Piece } from '../api/types'
import { member, runView } from '../testing/fixtures'
import {
  canCarry,
  customChoices,
  emptyLoadout,
  itemChoices,
  reconcile,
  riteChoices,
  setCustom,
  setOutBlock,
  setRite,
  setSlot,
  setStance,
  slotChoices,
  startingStance,
  toggleCarry,
  toSetOutRequest,
  type LoadoutForm,
} from './loadout'

const crew: Member[] = [
  member('halima', 'hem-needle'),
  member('musa', 'hem-needle'),
  member('daoud', 'iron-spade'),
  member('selma', null),
  member('nour', 'tally-cord', 'lost'),
]

/** The form with the given members in slots 0, 1, 2 (null leaves a hole). */
function slots(...ids: (string | null)[]): LoadoutForm {
  return ids.reduce(
    (form, id, index) => (id === null ? form : setSlot(form, crew, index, id)),
    emptyLoadout,
  )
}

const who = (form: LoadoutForm) => form.forward.map((slot) => slot?.member ?? null)
const carries = (form: LoadoutForm) => form.forward.map((slot) => slot?.carriesItem ?? null)

describe('the loadout’s slots', () => {
  it('fills an empty slot, and the member carries their item unless another carries it', () => {
    const form = slots(null, 'halima', 'daoud')
    expect(who(form)).toEqual([null, 'halima', 'daoud'])
    expect(carries(form)).toEqual([null, true, true])
    // Musa holds the same item as Halima, who carries it already.
    expect(carries(setSlot(form, crew, 0, 'musa'))).toEqual([false, true, true])
    expect(carries(slots('selma'))).toEqual([false, null, null])
  })

  it('empties a slot', () => {
    expect(who(setSlot(slots('halima', 'daoud'), crew, 0, null))).toEqual([null, 'daoud', null])
  })

  it('swaps two members, each keeping their stance', () => {
    const form = setStance(setStance(slots('halima', 'daoud'), 'halima', 'lead'), 'daoud', 'watch')
    const swapped = setSlot(form, crew, 0, 'daoud')
    expect(who(swapped)).toEqual(['daoud', 'halima', null])
    expect(swapped.forward.map((slot) => slot?.stance ?? null)).toEqual(['watch', 'lead', null])
    expect(setSlot(form, crew, 0, 'halima')).toEqual(form)
  })

  it('keeps the slot’s stance when another member takes it, and refuses one who stayed behind', () => {
    const form = setStance(slots('halima'), 'halima', 'lead')
    const replaced = setSlot(form, crew, 0, 'selma')
    expect(replaced.forward[0]).toEqual({ member: 'selma', stance: 'lead', carriesItem: false })
    expect(setSlot(form, crew, 1, 'nour')).toEqual(form)
  })

  it('starts the first card in the world’s first stance and the others in none', () => {
    const stance = (id: string): Piece => ({ id, name: id, description: '', picture: null })
    const catalogue: Catalogue = {
      crew: [],
      items: [],
      stances: [stance('lead'), stance('watch')],
      rites: [],
      customs: [],
    }
    expect([0, 1, 2].map((index) => startingStance(catalogue, index))).toEqual(['lead', null, null])
    const placed = setSlot(emptyLoadout, crew, 0, 'halima', 'lead')
    expect(placed.forward[0]?.stance).toBe('lead')
    // A stance the player took away stays away when another member takes the card.
    const cleared = setStance(placed, 'halima', null)
    expect(setSlot(cleared, crew, 0, 'selma', 'lead').forward[0]?.stance).toBeNull()
  })

  it('says why it cannot set out: no one forward, then who stayed behind, never a missing stance', () => {
    expect(setOutBlock(emptyLoadout, crew)).toEqual({ kind: 'no-one' })
    const two = slots('daoud', null, 'halima')
    expect(setOutBlock(two, crew)).toBeNull()
    expect(toSetOutRequest(two).forward.map((choice) => choice.stance)).toEqual([null, null])
    // Halima stayed behind after the form was made.
    const after = crew.map((m) => (m.member === 'halima' ? member('halima', 'hem-needle', 'lost') : m))
    expect(setOutBlock(two, after)).toEqual({ kind: 'stayed-behind', members: ['halima'] })
  })

  it('carries an item id only once per threshold, and only one the member holds', () => {
    const form = toggleCarry(slots('halima', 'musa', 'selma'), crew, 'musa')
    expect(carries(form)).toEqual([true, false, false])
    expect(canCarry(form, crew, 'musa')).toBe(false)
    expect(toggleCarry(form, crew, 'musa')).toEqual(form)
    expect(canCarry(form, crew, 'selma')).toBe(false)
    expect(carries(toggleCarry(form, crew, 'halima'))).toEqual([false, false, false])
    expect(canCarry(setSlot(form, crew, 0, null), crew, 'musa')).toBe(true)
  })
})

describe('the custom', () => {
  it('swears one custom, replaces it with another and clears it', () => {
    const one = setCustom(emptyLoadout, 'no-true-names')
    expect(one.custom).toBe('no-true-names')
    expect(setCustom(one, 'debts-said-plain').custom).toBe('debts-said-plain')
    expect(setCustom(one, null).custom).toBeNull()
  })
})

describe('the rite and the custom offered', () => {
  const piece = (id: string): Piece => ({ id, name: id, description: '', picture: null })
  const catalogue: Catalogue = {
    crew: [],
    items: [],
    stances: [],
    rites: ['salt-ring', 'bury-a-loaf', 'silent-hour'].map(piece),
    customs: ['no-true-names', 'debts-said-plain', 'none-left-behind'].map(piece),
  }
  const ids = (pieces: Piece[]) => pieces.map((p) => p.id)

  it('offers only the rites and customs the crew know, in the catalogue’s order', () => {
    const view = runView(crew, {
      rites: ['silent-hour', 'salt-ring'],
      customs: ['none-left-behind', 'no-true-names'],
    })
    expect(ids(riteChoices(view, catalogue))).toEqual(['salt-ring', 'silent-hour'])
    expect(ids(customChoices(view, catalogue))).toEqual(['no-true-names', 'none-left-behind'])
  })

  it('offers none of a kind the crew know nothing of', () => {
    const view = runView(crew, { rites: [], customs: ['debts-said-plain'] })
    expect(riteChoices(view, catalogue)).toEqual([])
    expect(ids(customChoices(view, catalogue))).toEqual(['debts-said-plain'])
  })
})

describe('the who-picker', () => {
  const team: Member[] = [
    member('halima', 'hem-needle'),
    member('musa', 'hem-needle', 'wounded'),
    member('daoud', 'iron-spade', 'wounded'),
    member('selma', null),
    member('nour', 'tally-cord', 'lost'),
  ]
  const view = runView(team)

  it('offers each walking member, marking who sits on another card and who on this one, then no one', () => {
    const form = slots('halima', 'musa')
    expect(slotChoices(view, form, 1).map(({ member, chosen, elsewhere }) => [member, chosen, elsewhere])).toEqual([
      ['halima', false, true],
      ['musa', true, false],
      ['daoud', false, false],
      ['selma', false, false],
      [null, false, false],
    ])
    expect(slotChoices(view, form, 2).find((choice) => choice.member === null)?.chosen).toBe(true)
  })

  it('keeps to rule facts: who, chosen, elsewhere, and nothing of how the picker draws them', () => {
    const choice = slotChoices(view, emptyLoadout, 0)[1]
    expect(choice).toEqual({ member: 'musa', chosen: false, elsewhere: false })
  })
})

describe('the item a member carries', () => {
  const view = runView(crew, { spares: ['salt-cake'] })

  it('offers carrying or leaving it first, then the exchanges', () => {
    const form = slots('halima', 'daoud')
    expect(itemChoices(view, form, 'halima')).toEqual([
      { kind: 'carry', chosen: true, allowed: true },
      { kind: 'leave', chosen: false },
      { kind: 'spare', item: 'salt-cake' },
      { kind: 'swap', item: 'iron-spade', holder: 'daoud' },
      { kind: 'down', item: null },
    ])
  })

  it('refuses carrying an item another forward member carries', () => {
    const form = slots('halima', 'musa')
    expect(itemChoices(view, form, 'musa').slice(0, 2)).toEqual([
      { kind: 'carry', chosen: false, allowed: false },
      { kind: 'leave', chosen: true },
    ])
  })

  it('offers only the exchanges to a member who holds nothing', () => {
    expect(itemChoices(view, slots('selma'), 'selma').map((choice) => choice.kind)).toEqual([
      'spare',
      'swap',
      'swap',
    ])
  })
})

describe('after an exchange', () => {
  it('drops a carry once the member’s hand is empty, and keeps the rest', () => {
    const form = slots('halima', 'daoud')
    const emptied = crew.map((m) => (m.member === 'daoud' ? { ...m, item: null } : m))
    expect(carries(reconcile(form, emptied))).toEqual([true, false, null])
    expect(reconcile(form, crew)).toBe(form)
  })

  it('drops the later carry once two forward members hold the same item', () => {
    const form = slots('halima', 'daoud')
    const doubled = crew.map((m) => (m.member === 'daoud' ? { ...m, item: 'hem-needle' } : m))
    expect(carries(reconcile(form, doubled))).toEqual([true, false, null])
  })
})

describe('the request', () => {
  const ready = setStance(setStance(slots(null, 'selma', 'daoud'), 'daoud', 'lead'), 'selma', 'watch')

  it('sends the filled slots in slot order, the rite and the one custom sworn', () => {
    const form = setRite(setCustom(ready, 'no-true-names'), 'salt-ring')
    expect(toSetOutRequest(form)).toEqual({
      forward: [
        { member: 'selma', stance: 'watch', carries_item: false },
        { member: 'daoud', stance: 'lead', carries_item: true },
      ],
      rite: 'salt-ring',
      customs: ['no-true-names'],
    })
  })

  it('sends no custom when none is sworn', () => {
    expect(toSetOutRequest(ready).customs).toEqual([])
    expect(toSetOutRequest(setCustom(setCustom(ready, 'no-true-names'), null)).customs).toEqual([])
  })
})
