// How often and in what order effects sound: a crew member's sound stays rare, so it does not wear
// out, and an encounter's waits for the Set out sound to end, however long the world's lasts. Everything
// else sounds at once.
// Pure; times are seconds on any one clock.

import type { Effect } from './files'

/** Between two sounds of one crew member, and between any two crew sounds. */
const SAME_MEMBER_S = 180
const ANY_MEMBER_S = 10

/** What has sounded, as far as it matters for what comes. */
export interface Past {
  /** When each crew member's sound last started, by crew id. */
  crew: Readonly<Record<string, number>>
  /** When the last Set out sound ends. */
  setOutEnds: number
}

export const nothingYet: Past = { crew: {}, setOutEnds: -Infinity }

/** When to start `effect`, whose file lasts `seconds`, asked for at `now`, and the past with it; null to
 * leave it out. */
export function paced(past: Past, effect: Effect, now: number, seconds: number): { at: number; past: Past } | null {
  switch (effect.kind) {
    case 'crew': {
      const last = past.crew[effect.member] ?? -Infinity
      const lastOfAny = Math.max(-Infinity, ...Object.values(past.crew))
      if (now - last < SAME_MEMBER_S || now - lastOfAny < ANY_MEMBER_S) return null
      return { at: now, past: { ...past, crew: { ...past.crew, [effect.member]: now } } }
    }
    case 'set-out':
      return { at: now, past: { ...past, setOutEnds: now + seconds } }
    case 'encounter':
      return { at: Math.max(now, past.setOutEnds), past }
    default:
      return { at: now, past }
  }
}
