// The catalogue's names for the ids a run carries, and the words the book uses for a member's
// standing. Pieces travel by id; the catalogue names them.

import type { Catalogue, CrewMember, Member, RunView } from '../api/types'
import { onJob } from '../camp/night'

export interface Names {
  crew: (id: string) => string
  member: (id: string) => CrewMember | undefined
  item: (id: string) => string
  stance: (id: string) => string
  rite: (id: string) => string
  custom: (id: string) => string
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
    rite: lookup(catalogue.rites),
    custom: lookup(catalogue.customs),
    any: (id) => (members.has(id) ? crew(id) : item(id)),
    prep: (id) => preps.get(id) ?? null,
  }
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

/** How many of a thing, in figures as the book counts ("1 clue", "3 parts"), or null for none. */
export function counted(n: number, one: string, many: string): string | null {
  if (n === 0) return null
  return `${n} ${n === 1 ? one : many}`
}

/** A member's standing on the Crew spread's right page: wounded, weary after a job tonight, else
 * as the run has them. */
export function crewStatus(run: RunView, member: Member): string {
  if (member.wounds.length > 0) return 'wounded'
  if (onJob(run, member.member)) return 'weary'
  return member.status
}

/** How a member is drawn: seated behind a salt bundle when they work a job tonight, else with
 * their own sling and staff when wounded, else standing. */
export type Shape = 'weary' | 'wounded' | 'fresh'

export function shapeOf(run: RunView, member: Member): Shape {
  if (onJob(run, member.member)) return 'weary'
  return member.wounds.length > 0 ? 'wounded' : 'fresh'
}

/** A member's standing in a loadout picker: what being sent forward means tonight, a wound and a
 * job both where they have both (the picker's icons, `flagsOf`, show the same). */
export function forwardStatus(run: RunView, member: Member): string {
  const spent = onJob(run, member.member)
  if (member.wounds.length > 0) {
    const wounded = `wounded · ${member.wounds.map((w) => w.name).join(', ')}`
    return spent ? `${wounded} · if sent, arrives spent` : wounded
  }
  if (spent) return 'weary · if sent, arrives spent'
  return 'fresh'
}

/** A standing icon beside a member (on a loadout card, in the Crew lineup and header, in the
 * who-picker): works a job tonight, or carries a wound. */
export type Flag = 'job' | 'wounded'

export function flagsOf(run: RunView, member: Member): Flag[] {
  const flags: Flag[] = []
  if (onJob(run, member.member)) flags.push('job')
  if (member.wounds.length > 0) flags.push('wounded')
  return flags
}

/** A member's flags in words, for whoever cannot see the icons: the wound first, null for none. */
export function flagWords(flags: Flag[]): string | null {
  const said: string[] = []
  if (flags.includes('wounded')) said.push('wounded')
  if (flags.includes('job')) said.push('works a job tonight')
  return said.length > 0 ? said.join(' and ') : null
}

/** A member's tag in the Crew spread's lineup and in the watch picker: their standing, and a second
 * line where there is one. */
export function campStatus(run: RunView, member: Member): [string, string | null] {
  if (onJob(run, member.member)) return ['on watch', 'weary tomorrow']
  if (member.wounds.length > 0) return ['wounded', member.wounds[0].name]
  return ['fresh', null]
}

/** The words a lineup figure is named by: every word of its tag, then the wound its icon shows
 * where the tag, which leads with a job, leaves it out. */
export function campWords(run: RunView, member: Member): string[] {
  const [first, second] = campStatus(run, member)
  const said = second === null ? [first] : [first, second]
  return member.wounds.length > 0 && first !== 'wounded' ? [...said, 'wounded'] : said
}
