// The reading a gift badge opens, on a loadout card and a crew pick slot: the gift, its picture,
// its words and its cost, as the Crew spread draws it (crew/EntryReading.tsx).

import type { Trait } from '../api/types'
import type { ReadingSpec } from '../book/usePicker'
import { EntryReading } from './EntryReading'
import { giftEntry } from './marks'

export function giftReading(trait: Trait): ReadingSpec {
  return { label: `Gift: ${trait.name}`, body: <EntryReading {...giftEntry(trait)} /> }
}
