// What the crew know of the threshold ahead, counted for the chip that opens it: its signs (the
// hour and weather it is crossed in among them), the rumours heard on the road, the clues heard
// at resting places (each with where) and the parts recon turned face-up. The stakes are always
// there, so they go uncounted.

import type { ThresholdView } from '../api/types'
import { counted } from '../book/names'

/** The chip's count line: "5 signs · 1 rumour · 2 clues · 1 part face-up". */
export function knownCount(threshold: ThresholdView): string {
  const parts = [
    counted(threshold.challenge.signs.length + threshold.conditions.length, 'sign', 'signs'),
    counted(threshold.rumours.length, 'rumour', 'rumours'),
    counted(threshold.clues.length, 'clue', 'clues'),
    counted(threshold.face_up.length, 'part face-up', 'parts face-up'),
  ].filter((part) => part !== null)
  return parts.length > 0 ? parts.join(' · ') : 'what is at stake'
}
