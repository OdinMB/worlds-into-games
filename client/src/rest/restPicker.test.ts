import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { RestAction, RestActionRequest } from '../api/types'
import { names } from '../book/names'
import type { PickerSpec } from '../book/usePicker'
import { actionOf, atRest, member, restingPlace } from '../testing/fixtures'
import { catalogue, kinds } from '../world/world'
import { chooseAndTake } from './restPicker'

const run = atRest([member('halima', 'hem-needle'), member('musa', 'blue-beads', 'wounded'), member('selma', null, 'wounded')], {
  spares: ['salt-cake'],
})
const book = { run, named: names(catalogue) }
const anchor = {} as HTMLElement

/** The page's picker, which only remembers what it was asked to show, and how. */
const shown: { how: 'toggled' | 'opened'; spec: PickerSpec }[] = []
const picker = {
  toggle: (_: HTMLElement, spec: PickerSpec) => void shown.push({ how: 'toggled', spec }),
  open: (_: HTMLElement, spec: PickerSpec) => void shown.push({ how: 'opened', spec }),
}
const send = vi.fn<(request: RestActionRequest) => void>()

beforeEach(() => {
  shown.length = 0
  send.mockClear()
})

const press = (action: RestAction) => chooseAndTake(picker, anchor, book, action, send)

/** Chooses the option with this key in the picker shown last. */
function choose(key: string) {
  const { spec } = shown.at(-1)!
  const index = spec.options.findIndex((option) => option.key === key)
  expect(index, key).toBeGreaterThanOrEqual(0)
  spec.onChoose(index)
}

describe('an action at a resting place that asks', () => {
  it('sends nothing before the last choice, then the payment, its payer and the wound chosen', () => {
    press(actionOf(restingPlace(), 'healer'))
    expect(shown.map(({ how, spec }) => [how, spec.title])).toEqual([['toggled', 'Paid with']])
    expect(send).not.toHaveBeenCalled()

    choose('blue-beads@musa')
    // The next question takes the place of the first on the same button, where a toggle would close it.
    expect(shown.map(({ how, spec }) => [how, spec.title]).slice(1)).toEqual([['opened', 'Whose wound']])
    expect(send).not.toHaveBeenCalled()

    choose('selma:selma-wound')
    expect(shown).toHaveLength(2)
    expect(send.mock.calls).toEqual([
      [{ action: 'healer', paid: 'blue-beads', payer: 'musa', patient: 'selma', wound: 'selma-wound' }],
    ])
  })

  it('names no payer where a spare pays', () => {
    press(actionOf(restingPlace(), 'barter'))
    expect(send).not.toHaveBeenCalled()
    choose('salt-cake')
    expect(send.mock.calls).toEqual([[{ action: 'barter', paid: 'salt-cake' }]])
  })

  it('says of each piece to learn whether it is a rite or a custom', () => {
    press(actionOf(restingPlace(), 'elder'))
    expect(shown[0]!.spec.options.map(({ key, sub }) => [key, sub])).toEqual([
      ['salt-ring', kinds.rite.a],
      ['no-true-names', kinds.custom.a],
    ])
  })
})

describe('an action that needs no choice', () => {
  it('is sent at once, with no picker', () => {
    press(actionOf(restingPlace(), 'bathhouse'))
    expect(shown).toEqual([])
    expect(send.mock.calls).toEqual([[{ action: 'bathhouse', paid: null }]])
  })
})
