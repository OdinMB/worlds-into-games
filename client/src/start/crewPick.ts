// Picking the starting crew: five of the ten, or five drawn at random from the run's seed (the
// owner's "Starting crew", 2026-11-25). The server checks the pick again (run/roll.py).

import type { NewRunRequest } from '../api/types'

export const CREW_SIZE = 5

export const RANDOMIZE: NewRunRequest = { randomize: true }

/** The pick with `member` added, or taken out if already picked; a sixth is not taken. */
export function togglePick(picked: string[], member: string): string[] {
  if (picked.includes(member)) return picked.filter((m) => m !== member)
  if (picked.length >= CREW_SIZE) return picked
  return [...picked, member]
}

export function canBegin(picked: string[]): boolean {
  return picked.length === CREW_SIZE
}

export function toNewRunRequest(picked: string[]): NewRunRequest {
  return { crew: picked }
}
