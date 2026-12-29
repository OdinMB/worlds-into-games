// Which music goes with which spread: the lively track on the road, the quiet one where there is a
// story to read or a rest to take. A spread one only looks something up on keeps what is playing, so
// leafing through the tabs never changes the music.

import type { Route } from '../book/route'
import type { Track } from './files'

/** The track for the spread asked for, null being the crew pick, while `playing` plays. */
export function trackFor(route: Route | null, playing: Track | null): Track {
  if (route === null) return 'road'
  switch (route.kind) {
    case 'challenge':
    case 'end':
      return 'road'
    case 'step':
    case 'told':
    case 'past':
    case 'rest':
      return 'reading'
    case 'crew':
    case 'items':
    case 'rites':
    case 'history':
    case 'settings':
      return playing ?? 'road'
  }
}
