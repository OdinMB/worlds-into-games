import { beforeEach, describe, expect, it, vi } from 'vitest'

import { names } from '../book/names'
import { exchangeOptions } from '../items/holding'
import { member, runView } from '../testing/fixtures'
import { choose, chosenIn, keysOf } from '../testing/picker'
import { catalogue } from '../world/world'
import { exchangePicker } from './exchangePicker'

const run = runView([member('halima', 'hem-needle'), member('musa', 'blue-beads'), member('selma', null)], {
  spares: ['cargo-salt-cake'],
})
const exchanged = vi.fn<(item: string | null) => void>()

beforeEach(() => {
  exchanged.mockClear()
})

/** The picker of the member with this id, as the Crew spread opens it. */
function pickerOf(id: string) {
  const holding = run.crew.find((one) => one.member === id)!.item
  return exchangePicker(names(catalogue), holding, exchangeOptions(run, id), exchanged)
}

describe('the Exchange picker on the Crew spread', () => {
  it('has the held item first, marked, which exchanges nothing', () => {
    const picker = pickerOf('halima')
    expect(keysOf(picker)).toEqual(['held', 'spare:cargo-salt-cake', 'swap:blue-beads', 'down'])
    expect(chosenIn(picker)).toEqual(['held'])
    choose(picker, 'held')
    expect(exchanged).not.toHaveBeenCalled()
  })

  it('exchanges, by each row after it, for the item that row names, or for none', () => {
    const picker = pickerOf('halima')
    for (const key of ['spare:cargo-salt-cake', 'swap:blue-beads', 'down']) choose(picker, key)
    expect(exchanged.mock.calls).toEqual([['cargo-salt-cake'], ['blue-beads'], [null]])
  })

  it('has no such row for an empty hand, whose first row is the first exchange', () => {
    const picker = pickerOf('selma')
    expect(keysOf(picker)).toEqual(['spare:cargo-salt-cake', 'swap:hem-needle', 'swap:blue-beads'])
    picker.onChoose(0)
    expect(exchanged.mock.calls).toEqual([['cargo-salt-cake']])
  })
})
