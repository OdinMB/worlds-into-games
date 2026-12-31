// The catalogue's names for the ids a run carries, the book's ways of counting and listing them,
// and the words it uses for a member's standing. Pieces travel by id; the catalogue names them.

import type { Catalogue, Challenge, Consequence, CrewMember, Member } from '../api/types'

export interface Names {
  crew: (id: string) => string
  member: (id: string) => CrewMember | undefined
  item: (id: string) => string
  stance: (id: string) => string
  /** A member's or an item's name, for an id that may be either. */
  any: (id: string) => string
  /** The name of a rite or a custom, or null for an id that is neither. */
  prep: (id: string) => string | null
}

export function names(catalogue: Catalogue): Names {
  const lookup = (pieces: { id: string; name: string }[]) => {
    const byId = new Map(pieces.map((piece) => [piece.id, piece.name]))
    return (id: string) => byId.get(id) ?? id
  }
  const crew = lookup(catalogue.crew)
  const item = lookup(catalogue.items)
  const members = new Map(catalogue.crew.map((member) => [member.id, member]))
  const preps = new Map([...catalogue.rites, ...catalogue.customs].map((p) => [p.id, p.name]))
  return {
    crew,
    member: (id) => members.get(id),
    item,
    stance: lookup(catalogue.stances),
    any: (id) => (members.has(id) ? crew(id) : item(id)),
    prep: (id) => preps.get(id) ?? null,
  }
}

/** Who or what an episode speaks of, a beat's actor or a consequence's target: a member, an
 * item, or the challenge itself. */
export function speaksOf(id: string, challenge: Pick<Challenge, 'id' | 'name'>, named: Names): string {
  return id === challenge.id ? challenge.name : named.any(id)
}

const ORDINALS = [
  'First',
  'Second',
  'Third',
  'Fourth',
  'Fifth',
  'Sixth',
  'Seventh',
  'Eighth',
  'Ninth',
  'Tenth',
  'Eleventh',
  'Twelfth',
  'Thirteenth',
  'Fourteenth',
  'Fifteenth',
  'Sixteenth',
  'Seventeenth',
  'Eighteenth',
  'Nineteenth',
  'Twentieth',
]

/** The book's word for the `n`th, counted from 1: First, Second, ... */
export function ordinal(n: number): string {
  return ORDINALS[n - 1] ?? `${n}th`
}

/** A step of an episode in words, as its pages name it: "The first step". */
export function stepLabel(n: number): string {
  return `The ${ordinal(n).toLowerCase()} step`
}

const CARDINALS =['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten']

/** The book's word for how many, from 1: One, Two, ...; in figures past ten. */
export function cardinal(n: number): string {
  return CARDINALS[n - 1] ?? `${n}`
}

/** How many of a thing, in figures as the book counts ("1 clue", "3 parts"), or null for none. */
export function counted(n: number, one: string, many: string): string | null {
  if (n === 0) return null
  return `${n} ${n === 1 ? one : many}`
}

/** Names in a sentence: "A", "A and B", "A, B and C". */
export function listed(words: string[]): string {
  if (words.length <= 1) return words.join('')
  return `${words.slice(0, -1).join(', ')} and ${words[words.length - 1]}`
}

/** How a consequence card names its kind (book/paper.tsx), the words a screen reader hears for it
 * too (episode/announce.ts), and the lines of The crossing and of History. */
export function consequenceLabel(kind: Consequence['kind']): string {
  return kind === 'gained' ? 'Gained:' : 'Lost:'
}

/** The label of the items given up at a crossing, beside its Gained and Lost lines. */
export const GIVEN_UP = 'Given up:'

/** The line on a member who stayed behind at a crossing, by name. */
export function stayedBehind(name: string): string {
  return `${name} stayed behind.`
}

/** A member's standing in a loadout picker: the wounds they would carry forward, else fresh. */
export function forwardStatus(member: Member): string {
  if (member.wounds.length === 0) return 'fresh'
  return `wounded · ${member.wounds.map((w) => w.name).join(', ')}`
}

/** A standing icon beside a member (on a loadout card, in the Crew lineup and header, in the
 * who-picker): a wound carried. */
export type Flag = 'wounded'

export function flagsOf(member: Member): Flag[] {
  return member.wounds.length > 0 ? ['wounded'] : []
}

/** A member's flags in words, for whoever cannot see the icons, less what the visible status word
 * beside them (`said`) already says, so a screen reader hears it once; null for none. */
export function flagWords(flags: Flag[], said?: string): string | null {
  const words = flags.filter((flag) => flag !== said)
  return words.length > 0 ? words.join(', ') : null
}
