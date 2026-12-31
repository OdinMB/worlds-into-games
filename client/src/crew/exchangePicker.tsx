// The Exchange picker of a member on the Crew spread. A loadout card has one of its own, with carry and
// leave on top (challenge/pickers.tsx).

import type { Names } from '../book/names'
import { ItemPic } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import type { PickerSpec } from '../book/usePicker'
import { exchangeOption, type ExchangeOption } from '../items/holding'

/** What the member holds, marked, then the exchanges (a spare, another walker's item, or putting it
 * down); choosing one hands on its item, or null to put it down. */
export function exchangePicker(
  named: Names,
  holding: string | null,
  choices: ExchangeOption[],
  choose: (item: string | null) => void,
): PickerSpec {
  const kept: PickerOption[] =
    holding === null
      ? []
      : [{ key: 'held', label: named.item(holding), picture: <ItemPic item={holding} className="opic" />, chosen: true }]
  const offered = choices.map((choice): PickerOption => {
    const { item, ...option } = exchangeOption(choice, named, 'with the spares')
    return { ...option, picture: item === null ? undefined : <ItemPic item={item} className="opic" /> }
  })
  return {
    title: 'Exchange',
    options: [...kept, ...offered],
    onChoose: (index) => {
      const choice = choices[index - kept.length]
      if (choice !== undefined) choose(choice.item)
    },
  }
}
