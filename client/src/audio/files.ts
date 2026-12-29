// The game's sounds: which file each is. The world's are found in its `sounds/` by name, as its pictures
// are (world/pictures.ts), and what it has no file for is silent (ADR-0063); the sounds of the book itself
// are the engine's, in shared/ here.

import type { Consequence } from '../api/types'
import { inFolder } from '../world/folder'
import { book } from '../world/world'
import chip from './shared/chip.mp3?url&no-inline'
import gained from './shared/gained.mp3?url&no-inline'
import grave from './shared/grave.mp3?url&no-inline'
import lost from './shared/lost.mp3?url&no-inline'
import pageTurn from './shared/page-turn.mp3?url&no-inline'

const WORLD = inFolder(
  import.meta.glob<string>('@world/sounds/**/*.mp3', { query: '?url&no-inline', import: 'default', eager: true }),
  'sounds',
)

/** The music: one track for the road and the crew, a quieter one for reading. */
export type Track = 'road' | 'reading'

/** The two tracks, and what runs under both: in Salt Caravan the wind. */
export type LoopName = Track | 'background'

/** A sound that plays once. `choice` is the small sound of anything chosen or set. */
export type Effect =
  | { kind: 'page-turn' | 'choice' | 'set-out' | 'gained' | 'lost' | 'grave' }
  | { kind: 'encounter'; challenge: string }
  | { kind: 'crew'; member: string }

/** The effects that belong to no content, loaded as soon as sound has started. */
export const COMMON: readonly Effect[] = [
  { kind: 'choice' },
  { kind: 'page-turn' },
  { kind: 'set-out' },
  { kind: 'gained' },
  { kind: 'lost' },
  { kind: 'grave' },
]

/** An effect's file, or null where the world has none. */
export function fileOf(effect: Effect): string | null {
  switch (effect.kind) {
    case 'choice':
      return chip
    case 'page-turn':
      return pageTurn
    case 'gained':
      return gained
    case 'lost':
      return lost
    case 'grave':
      return grave
    case 'set-out':
      return WORLD.get('set-out.mp3') ?? null
    case 'encounter':
      return WORLD.get(`encounters/${effect.challenge}.mp3`) ?? null
    case 'crew':
      return WORLD.get(`crew/${effect.member}.mp3`) ?? null
  }
}

/** The sound of a step's consequence: a grave one has its own, whatever it is. */
export function outcomeEffect(consequence: Consequence): Effect {
  return { kind: consequence.grave ? 'grave' : consequence.kind }
}

export interface Loop {
  file: string
  /** The loop's exact length, where its file carries `LOOP_START` of itself at each end; null for a
   * file as it comes, which the player makes seamless itself (seam.ts). */
  seconds: number | null
}

/** Seconds of itself a loop's file carries before its start and after its end, where the book gives its
 * length. An mp3 begins with a little silence that browsers trim differently, so the player loops this
 * far inside the file, where a small shift is never heard (ADR-0057; .context/development.md says how the
 * files are made). */
export const LOOP_START = 0.5

/** A loop, or null where the world has none. How loud it is against the others is its file's own. */
function loop(name: LoopName): Loop | null {
  const file = WORLD.get(`music/${name}.mp3`)
  return file === undefined ? null : { file, seconds: book.loops[name].seconds }
}

export const LOOPS: Readonly<Record<LoopName, Loop | null>> = {
  road: loop('road'),
  reading: loop('reading'),
  background: loop('background'),
}
