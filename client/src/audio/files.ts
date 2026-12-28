// The game's sounds: which file each is, served from public/audio/ and keyed by content id as the
// art is (../art.ts), and the three loops, each with its exact length and level. Content without a
// sound of its own gives none.

import type { Consequence } from '../api/types'

const AUDIO = '/audio'

/** The music: the lively track for the road and the crew, the quiet one for reading. */
export type Track = 'caravan-of-nights' | 'thousand-and-one'

/** A sound that plays once. `choice` is the small sound of anything chosen or set. */
export type Effect =
  | { kind: 'page-turn' | 'choice' | 'set-out' | 'gained' | 'lost' | 'grave' }
  | { kind: 'encounter'; challenge: string }
  | { kind: 'crew'; member: string }

/** The crew members with a sound, by crew id. */
const CREW: ReadonlySet<string> = new Set([
  'amastan',
  'daoud',
  'farida',
  'halima',
  'idir',
  'musa',
  'nour',
  'selma',
  'tiziri',
  'zaid',
])

/** The challenges with a sound, by challenge id. */
const ENCOUNTERS: ReadonlySet<string> = new Set([
  'empty-waystation',
  'lender-of-shade',
  'noon-city',
  'returning-string',
  'seven-ropes',
  'stranger-at-the-fire',
  'wadi-wedding',
  'white-crust',
])

/** The effects that belong to no content, loaded as soon as sound has started. */
export const COMMON: readonly Effect[] = [
  { kind: 'choice' },
  { kind: 'page-turn' },
  { kind: 'set-out' },
  { kind: 'gained' },
  { kind: 'lost' },
  { kind: 'grave' },
]

/** An effect's file, or null where the content has no sound. */
export function fileOf(effect: Effect): string | null {
  switch (effect.kind) {
    case 'choice':
      return `${AUDIO}/book/chip.mp3`
    case 'page-turn':
    case 'set-out':
      return `${AUDIO}/book/${effect.kind}.mp3`
    case 'gained':
    case 'lost':
    case 'grave':
      return `${AUDIO}/outcomes/${effect.kind}.mp3`
    case 'encounter':
      return ENCOUNTERS.has(effect.challenge) ? `${AUDIO}/encounters/${effect.challenge}.mp3` : null
    case 'crew':
      return CREW.has(effect.member) ? `${AUDIO}/crew/${effect.member}.mp3` : null
  }
}

/** The sound of a step's consequence: a grave one has its own, whatever it is. */
export function outcomeEffect(consequence: Consequence): Effect {
  return { kind: consequence.grave ? 'grave' : consequence.kind }
}

export interface Loop {
  file: string
  /** The loop's exact length. */
  seconds: number
  /** Its loudness against the music's volume, 0 to 1. */
  level: number
}

/** Seconds of itself a loop's file carries before its start and after its end. An mp3 begins with a
 * little silence that browsers trim differently, so the player loops this far inside the file, where
 * a small shift is never heard (ADR-0057; .context/development.md says how the files are made). */
export const LOOP_START = 0.5

export const LOOPS: Readonly<Record<Track | 'wind', Loop>> = {
  'caravan-of-nights': { file: `${AUDIO}/music/caravan-of-nights.mp3`, seconds: 68.568322, level: 1 },
  'thousand-and-one': { file: `${AUDIO}/music/thousand-and-one.mp3`, seconds: 68.684422, level: 1 },
  // Under both tracks, about 15 dB below them by measurement; at 0.3 it was 25 below and not heard.
  wind: { file: `${AUDIO}/music/wind.mp3`, seconds: 25.000249, level: 1 },
}
