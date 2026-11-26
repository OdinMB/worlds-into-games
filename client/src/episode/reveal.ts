// What a crossed threshold turned face-up, counted for the chip on the told page that opens it:
// its parts, what it knew of the crew (its hook), and the lines on what decided it.

import type { Reveal } from '../api/types'
import { counted } from '../book/names'

/** The chip's count line: "3 parts · what it knew of the crew · what decided it". */
export function revealCount(reveal: Reveal): string {
  const parts = [
    counted(reveal.parts.length, 'part', 'parts'),
    reveal.hook && 'what it knew of the crew',
    reveal.deciding.length > 0 && 'what decided it',
  ].filter((part) => typeof part === 'string')
  return parts.length > 0 ? parts.join(' · ') : 'what was hidden'
}
