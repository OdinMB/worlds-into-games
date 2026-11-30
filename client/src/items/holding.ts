// Who holds what in a run: the catalogue's entry for what a member holds, the walking crew (a
// member who stayed behind holds nothing), the walking members who carry an item kind, in crew
// order, and how many lie spare, with the words a screen reader is given for them; what a walking
// member may come to hold by an exchange, which is free at any time before the run ends, at a
// resting place or not (run/exchange.py); and what may pay for a resting place's action, a spare
// or a walker's carried item (run/rest.py). The server stays the authority.

import type { Catalogue, Member, Piece, RunView } from '../api/types'
import { listed, type Names } from '../book/names'

/** One way a member may exchange: take a spare, swap with the walker who holds the item, or put
 * their own item down among the spares. `item` is what the request sends. */
export type ExchangeOption =
  | { kind: 'spare'; item: string }
  | { kind: 'swap'; item: string; holder: string }
  | { kind: 'down'; item: null }

/** One thing that can pay for a resting place's action: a kind of spare, or the item one walking
 * member carries, who then gives it up (run/rest.py, ADR-0038). */
export type PaymentOption =
  | { kind: 'spare'; item: string }
  | { kind: 'carried'; item: string; carrier: string }

/** What may pay for a resting place's action, as the player picks: each kind of spare once, then
 * every walking member's carried item, one option per carrier, in crew order. No rule picks for
 * the player, so two walkers carrying one kind are two options. */
export function paymentOptions(run: RunView): PaymentOption[] {
  const spares = [...new Set(run.spares)].map((item): PaymentOption => ({ kind: 'spare', item }))
  const carried = walking(run).flatMap((member): PaymentOption[] =>
    member.item === null ? [] : [{ kind: 'carried', item: member.item, carrier: member.member }],
  )
  return [...spares, ...carried]
}

/** The catalogue's entry for what a member holds, or nothing where they hold nothing: what a
 * loadout card's item tip and its Exchange picker say of it. */
export function heldItem(catalogue: Catalogue, member: Member | undefined): Piece | undefined {
  const holding = member?.item ?? null
  return holding === null ? undefined : catalogue.items.find((piece) => piece.id === holding)
}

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

/** An exchange as an Exchange picker offers it: its key, the item's name, how it comes (from the
 * spares, a swap with its holder) and the item whose picture it shows; putting one's own down has
 * no picture, and its line is the caller's (`down`). The Crew spread's picker and a loadout card's
 * both build from this; the card adds carry and leave on top. */
export interface ExchangeWords {
  key: string
  label: string
  sub: string
  item: string | null
}

export function exchangeOption(choice: ExchangeOption, named: Names, down: string): ExchangeWords {
  switch (choice.kind) {
    case 'spare':
      return { key: `spare:${choice.item}`, label: named.item(choice.item), sub: 'from the spares', item: choice.item }
    case 'swap':
      return {
        key: `swap:${choice.item}`,
        label: named.item(choice.item),
        sub: `swap with ${named.crew(choice.holder)}`,
        item: choice.item,
      }
    case 'down':
      return { key: 'down', label: 'Put it down', sub: down, item: null }
  }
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
 * ` · `. The Items spread draws the carriers as a mark of pictures (items/Carriers.tsx) and the
 * spares not at all, and gives a screen reader, and the chip's reading, these words; it shows no
 * item the caravan lacks, so neither does this line. */
export function holdingLine(holders: Holders, named: Names): string {
  const parts: string[] = []
  const carriers = holders.carriers.map((id) => named.crew(id))
  if (carriers.length > 0) parts.push(`Carried by ${listed(carriers)}`)
  if (holders.spares === 1) parts.push('Spare')
  if (holders.spares > 1) parts.push(`${holders.spares} spare`)
  return parts.join(' · ')
}
