// Who holds what in a run: the walking crew (a member who stayed behind holds nothing), the
// walking members who carry an item kind, in crew order, and how many lie spare, with the words
// a screen reader is given for them; and what a walking member may come to hold by an exchange, which is free
// at any time before the run ends, at a resting place or not (run/exchange.py). The server stays
// the authority.

import type { Member, RunView } from '../api/types'
import { listed, type Names } from '../book/names'

/** One way a member may exchange: take a spare, swap with the walker who holds the item, or put
 * their own item down among the spares. `item` is what the request sends. */
export type ExchangeOption =
  | { kind: 'spare'; item: string }
  | { kind: 'swap'; item: string; holder: string }
  | { kind: 'down'; item: null }

/** The members still walking, in crew order. */
export function walking(run: RunView): Member[] {
  return run.crew.filter((member) => member.status !== 'lost')
}

/** What a walking member may come to hold: each kind of spare but what they hold, each other
 * walker's item (unless it is among the spares too, which the server takes first), or nothing. */
export function exchangeOptions(run: RunView, member: string): ExchangeOption[] {
  const self = walking(run).find((m) => m.member === member)
  if (self === undefined) return []
  const spares = new Set(run.spares)
  const options: ExchangeOption[] = [...spares]
    .filter((item) => item !== self.item)
    .map((item) => ({ kind: 'spare', item }))
  const offered = new Set<string>()
  for (const other of walking(run)) {
    const item = other.item
    if (other.member === member || item === null || item === self.item) continue
    if (spares.has(item) || offered.has(item)) continue
    offered.add(item)
    options.push({ kind: 'swap', item, holder: other.member })
  }
  if (self.item !== null) options.push({ kind: 'down', item: null })
  return options
}

export interface Holders {
  /** The walking members carrying the item, by id, in crew order. */
  carriers: string[]
  /** How many of the item lie among the spares. */
  spares: number
}

export function holdersOf(run: RunView, item: string): Holders {
  return {
    carriers: walking(run)
      .filter((member) => member.item === item)
      .map((member) => member.member),
    spares: run.spares.filter((spare) => spare === item).length,
  }
}

/** The holders of an item the caravan has, in words: its carriers, its spares, both joined by
 * ` · `. The Items spread draws them as a mark of pictures (items/Carriers.tsx) and gives a screen
 * reader these words; it shows no item the caravan lacks, so neither does this line. */
export function holdingLine(holders: Holders, named: Names): string {
  const parts: string[] = []
  const carriers = holders.carriers.map((id) => named.crew(id))
  if (carriers.length > 0) parts.push(`Carried by ${listed(carriers)}`)
  if (holders.spares === 1) parts.push('Spare')
  if (holders.spares > 1) parts.push(`${holders.spares} spare`)
  return parts.join(' · ')
}
