// The open book's own sounds, for its page turn to call: a leaf that starts to turn, and what comes to
// lie open for the first time (audio/moments.ts), remembered here while the page stays open.

import { useRef } from 'react'

import type { Spread } from '../book/spread'
import { momentsOf, nothingHeard } from './moments'
import { player } from './player'

export function useBookSounds(): { onTurn: () => void; onLanded: (spread: Spread) => void } {
  const heard = useRef(nothingHeard)
  return {
    onTurn: () => player.play({ kind: 'page-turn' }),
    onLanded: (spread) => {
      const { heard: now, effect } = momentsOf(heard.current, spread)
      heard.current = now
      if (effect !== null) player.play(effect)
    },
  }
}
