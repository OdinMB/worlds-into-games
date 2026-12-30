// Picking the starting crew: five of the ten, chosen one by one or drawn at random into the pick,
// and either way the player sets out only by confirming the five (the owner's "Starting crew",
// 2026-11-25). The server checks the pick again (run/roll.py).

import type { NewRunRequest } from '../api/types'
import { cardinal } from '../book/names'

/** How many sign on. The server holds the same number (run/state.py); the client has it only here. */
export const CREW_SIZE = 5

/** The same in words, as the page's labels say it: *five*. */
export const CREW_SIZE_WORD = cardinal(CREW_SIZE).toLowerCase()

/** The pick with `member` added, or taken out if already picked; a sixth is not taken. */
export function togglePick(picked: string[], member: string): string[] {
  if (picked.includes(member)) return picked.filter((m) => m !== member)
  if (picked.length >= CREW_SIZE) return picked
  return [...picked, member]
}

/** Five different members drawn at random from `crew`, for the player to look over before setting
 * out: a copy is shuffled only as far as its first five places (a partial Fisher-Yates shuffle),
 * each place taking one of the members not yet drawn. A crew of fewer than five is drawn whole. */
export function drawFive(crew: readonly string[], random: () => number = Math.random): string[] {
  const deck = [...crew]
  const places = Math.min(CREW_SIZE, deck.length)
  for (let place = 0; place < places; place++) {
    const drawn = place + Math.floor(random() * (deck.length - place))
    const member = deck[drawn]
    deck[drawn] = deck[place]
    deck[place] = member
  }
  return deck.slice(0, places)
}

export function canBegin(picked: string[]): boolean {
  return picked.length === CREW_SIZE
}

export function toNewRunRequest(picked: string[]): NewRunRequest {
  return { crew: picked }
}
