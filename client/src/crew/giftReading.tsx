// The readings a member's gifts open on a loadout card and a crew pick slot: a gift badge's, the
// gift, its picture, its words and its cost, as the Crew spread draws it (crew/EntryReading.tsx);
// and the gifts mark's on a compact book, every gift of the member drawn the same way.

import type { Trait } from '../api/types'
import type { ReadingSpec } from '../book/usePicker'
import { EntryReading } from './EntryReading'
import { giftEntry, type Entry } from './marks'

export function giftReading(trait: Trait): ReadingSpec {
  return { label: `Gift: ${trait.name}`, body: <EntryReading {...giftEntry(trait)} /> }
}

export function giftsReading(member: string, gifts: Entry[]): ReadingSpec {
  return {
    label: `Gifts of ${member}`,
    body: (
      <>
        {gifts.map((gift, i) => (
          <EntryReading key={i} {...gift} />
        ))}
      </>
    ),
  }
}
