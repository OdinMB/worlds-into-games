// Who holds an item kind in a run, and the line the book gives it: the walking members who carry
// one, in crew order, and how many lie spare. A member who stayed behind holds nothing.

import type { RunView } from '../api/types'
import type { Names } from '../book/names'
import { walking } from '../camp/night'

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

/** Names in a sentence: "A", "A and B", "A, B and C". */
function listed(words: string[]): string {
  if (words.length <= 1) return words.join('')
  return `${words.slice(0, -1).join(', ')} and ${words[words.length - 1]}`
}

/** The holders of an item the caravan has, as the book says them: its carriers, its spares, both
 * joined by ` · `. The Items spread shows no item the caravan lacks, so neither does this line. */
export function holdingLine(holders: Holders, named: Names): string {
  const parts: string[] = []
  const carriers = holders.carriers.map((id) => named.crew(id))
  if (carriers.length > 0) parts.push(`Carried by ${listed(carriers)}`)
  if (holders.spares === 1) parts.push('Spare')
  if (holders.spares > 1) parts.push(`${holders.spares} spare`)
  return parts.join(' · ')
}
