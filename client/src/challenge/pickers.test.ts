import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { Member } from '../api/types'
import { player } from '../audio/player'
import { names } from '../book/names'
import { member, runView } from '../testing/fixtures'
import { choose, chosenIn, keysOf } from '../testing/picker'
import { catalogue } from '../world/world'
import { emptyLoadout, setSlot, type ForwardSlot, type LoadoutForm } from './loadout'
import { hasItemChoices, itemPicker, prepPicker, stancePicker, whoPicker, type LoadoutBook } from './pickers'

const crew: Member[] = [
  member('halima', 'hem-needle'),
  member('musa', 'blue-beads', 'wounded'),
  member('selma', null),
  member('nour', 'tally-cord', 'lost'),
]

const change = vi.fn<(form: LoadoutForm) => void>()
const exchange = vi.fn<(member: string, item: string | null) => void>()
const sounded = vi.spyOn(player, 'play')

beforeEach(() => {
  change.mockClear()
  exchange.mockClear()
  sounded.mockClear()
})

function book(form: LoadoutForm, walkers = crew): LoadoutBook {
  const run = runView(walkers, { spares: ['cargo-salt-cake'] })
  return { run, catalogue, named: names(catalogue), form, change, exchange }
}

/** The form with these members forward, on the first cards. */
const forward = (...ids: string[]) => ids.reduce((form, id, index) => setSlot(form, crew, index, id), emptyLoadout)

const slotOf = (form: LoadoutForm, index: number): ForwardSlot => form.forward[index]!

/** Who stands on each card of the form the last choice left. */
const whoNow = () => change.mock.lastCall![0].forward.map((slot) => slot?.member ?? null)

describe('who steps forward', () => {
  it('puts the member of the chosen row on the card, in the stance it starts with', () => {
    const picker = whoPicker(book(emptyLoadout), 0)
    expect(keysOf(picker)).toEqual(['halima', 'musa', 'selma', 'no one'])
    expect(chosenIn(picker)).toEqual(['no one'])
    choose(picker, 'musa')
    expect(change.mock.calls).toEqual([
      [{ ...emptyLoadout, forward: [{ member: 'musa', stance: catalogue.stances[0]!.id, carriesItem: true }, null, null] }],
    ])
    expect(sounded.mock.calls).toEqual([[{ kind: 'crew', member: 'musa' }]])
  })

  it('swaps with the card a member already stands on, and empties the card for no one', () => {
    const picker = whoPicker(book(forward('halima', 'musa')), 1)
    expect(chosenIn(picker)).toEqual(['musa'])
    choose(picker, 'halima')
    expect(whoNow()).toEqual(['musa', 'halima', null])
    choose(picker, 'no one')
    expect(whoNow()).toEqual(['halima', null, null])
  })

  it('has no sound for the member who stands there already, nor for no one', () => {
    const picker = whoPicker(book(forward('halima')), 0)
    choose(picker, 'halima')
    choose(picker, 'no one')
    expect(sounded).not.toHaveBeenCalled()
  })
})

describe('a member’s stance', () => {
  it('is the one of the chosen row, or none in the last', () => {
    const form = forward('halima')
    const picker = stancePicker(book(form), slotOf(form, 0))
    expect(keysOf(picker)).toEqual([...catalogue.stances.map(({ id }) => id), 'none'])
    expect(chosenIn(picker)).toEqual(['none'])
    const stanceNow = () => change.mock.lastCall![0].forward[0]!.stance
    for (const { id } of catalogue.stances) {
      choose(picker, id)
      expect(stanceNow()).toBe(id)
    }
    choose(picker, 'none')
    expect(stanceNow()).toBeNull()
  })
})

describe('a member’s item', () => {
  it('is carried or left by the first two rows, without the server', () => {
    const form = forward('halima')
    const picker = itemPicker(book(form), slotOf(form, 0))
    expect(keysOf(picker)).toEqual(['carry', 'leave', 'spare:cargo-salt-cake', 'swap:blue-beads', 'down'])
    expect(chosenIn(picker)).toEqual(['carry'])
    // what is so already changes nothing
    choose(picker, 'carry')
    expect(change).not.toHaveBeenCalled()
    choose(picker, 'leave')
    const left = change.mock.lastCall![0]
    expect(left.forward[0]).toEqual({ ...slotOf(form, 0), carriesItem: false })
    choose(itemPicker(book(left), slotOf(left, 0)), 'carry')
    expect(change.mock.lastCall![0]).toEqual(form)
    expect(exchange).not.toHaveBeenCalled()
  })

  it('is exchanged by the rows after them, for the item each names or for none', () => {
    const form = forward('halima')
    const picker = itemPicker(book(form), slotOf(form, 0))
    for (const key of ['spare:cargo-salt-cake', 'swap:blue-beads', 'down']) choose(picker, key)
    expect(exchange.mock.calls).toEqual([
      ['halima', 'cargo-salt-cake'],
      ['halima', 'blue-beads'],
      ['halima', null],
    ])
    expect(change).not.toHaveBeenCalled()
  })

  it('has no carry and leave for an empty hand, whose first row is the first exchange', () => {
    const form = forward('selma')
    const picker = itemPicker(book(form), slotOf(form, 0))
    expect(keysOf(picker)).toEqual(['spare:cargo-salt-cake', 'swap:hem-needle', 'swap:blue-beads'])
    picker.onChoose(0)
    expect(exchange.mock.calls).toEqual([['selma', 'cargo-salt-cake']])
  })

  it('cannot be carried beside another of its kind', () => {
    const alike = crew.map((one) => (one.member === 'musa' ? { ...one, item: 'hem-needle' } : one))
    const form = [0, 1].reduce((held, index) => setSlot(held, alike, index, alike[index]!.member), emptyLoadout)
    const [carry] = itemPicker(book(form, alike), slotOf(form, 1)).options
    expect(carry).toMatchObject({ key: 'carry', disabled: true })
  })

  it('has nothing to choose where no one holds anything', () => {
    const form = forward('selma')
    const alone = { ...book(form), run: runView([member('selma')]) }
    expect(hasItemChoices(alone, slotOf(form, 0))).toBe(false)
    expect(hasItemChoices(book(form), slotOf(form, 0))).toBe(true)
  })
})

describe('a rite or a custom', () => {
  it('is the piece of the chosen row, or none in the last', () => {
    const chosen = vi.fn<(id: string | null) => void>()
    const pieces = catalogue.rites.slice(0, 2)
    const spec = { title: 'Change', pieces, none: 'None of them', choose: chosen }
    const picker = prepPicker({ ...spec, current: pieces[1] })
    expect(keysOf(picker)).toEqual([...pieces.map(({ id }) => id), 'None of them'])
    expect(chosenIn(picker)).toEqual([pieces[1]!.id])
    expect(picker.about).toBe(pieces[1]!.description)
    for (const key of keysOf(picker)) choose(picker, key)
    expect(chosen.mock.calls).toEqual([[pieces[0]!.id], [pieces[1]!.id], [null]])
    expect(chosenIn(prepPicker({ ...spec, current: undefined }))).toEqual(['None of them'])
  })
})
