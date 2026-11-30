// A member's marks as their crew page shows them: each gift (a trait) and the wound on a chip of
// its own, with its name, and the scars tended wounds left, one chip for a lone scar and one for
// all of them once there are two, so the page holds them however many the road gives. Each
// chip's reading holds its entries in full: a gift's or scar's gift and cost, a wound's cost.
// And a member's gifts gathered on one mark, as a compact book draws them over a small figure.

import type { Member, Trait } from '../api/types'

export interface Entry {
  kind: 'Gift' | 'Wound' | 'Scar'
  name: string
  /** The gift, or what the wound costs. */
  line: string
  /** A gift's or a scar's cost. */
  cost?: string
  /** The trait id, for a gift only, so the book can draw its picture. */
  trait?: string
}

export interface Mark {
  id: string
  kind: Entry['kind'] | 'Scars'
  /** The name on the chip: the first scar's, where the chip holds several. */
  name: string
  /** How many more scars the chip holds beyond the one it names. */
  more: number
  entries: Entry[]
}

function entry(kind: 'Gift' | 'Scar', trait: Trait): Entry {
  return { kind, name: trait.name, line: trait.gift, cost: trait.cost }
}

/** A gift read as an entry, naming its trait for its picture (scars have none), wherever the book
 * reads one: on a crew page and from a loadout card's gift badge. */
export function giftEntry(trait: Trait): Entry {
  return { ...entry('Gift', trait), trait: trait.id }
}

/** A member's gifts on one mark: the gift whose picture it shows, how many more it holds, and
 * every gift as an entry for its reading. */
export interface GiftsMark {
  /** The trait id of the gift on its face. */
  face: string
  more: number
  entries: Entry[]
}

/** A member's gifts gathered on one mark, as a compact book's loadout card and crew pick slot
 * draw them, where a row of badges would cover the small bust: the first gift with a picture on
 * its face, and every gift, pictured or not, in its reading. Nothing where no gift has a picture,
 * as the row draws none. */
export function giftsMark(traits: Trait[], pictured: (trait: Trait) => boolean): GiftsMark | null {
  const face = traits.find(pictured)
  if (face === undefined) return null
  return { face: face.id, more: traits.length - 1, entries: traits.map(giftEntry) }
}

function single(id: string, only: Entry): Mark {
  return { id, kind: only.kind, name: only.name, more: 0, entries: [only] }
}

/** Whether a wide crew page writes a mark out on a paper slip of its own, rather than its chip
 * that reads it: every gift and the wound, and a lone scar unless a wound is there too, since a
 * wound and a scar slip together with the longest item ran past the page's foot at 1366x768; two
 * or more scars are always their one chip. */
export function onSlip(mark: Mark, all: Mark[]): boolean {
  if (mark.kind === 'Scars') return false
  if (mark.kind === 'Scar') return !all.some((other) => other.kind === 'Wound')
  return true
}

/** The member's gifts, then their wound, then their scars; a member the run no longer has shows
 * only the gifts the catalogue gives them. */
export function marks(traits: Trait[], member: Member | undefined): Mark[] {
  const gifts = traits.map((trait) => single(trait.id, giftEntry(trait)))
  const wounds = (member?.wounds ?? []).map((wound) =>
    single(wound.id, { kind: 'Wound', name: wound.name, line: wound.cost }),
  )
  const scars = (member?.scars ?? []).map((scar) => single(scar.id, entry('Scar', scar)))
  const scarred: Mark[] =
    scars.length < 2
      ? scars
      : [
          {
            id: 'scars',
            kind: 'Scars',
            name: scars[0].name,
            more: scars.length - 1,
            entries: scars.flatMap((scar) => scar.entries),
          },
        ]
  return [...gifts, ...wounds, ...scarred]
}
