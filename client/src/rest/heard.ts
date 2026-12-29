// What the crew have heard of the road ahead, threshold by threshold, for the Resting place
// spread: what recon turned up at the next threshold (its parts face-up and its clues, each with
// where it was heard), then at each later threshold it reached (ADR-0031), in road order. The next
// threshold is told only once recon found something there; a later one only once recon reached
// it, which the server's `ahead` already keeps to. Nothing is told of a threshold beyond that.

import type { Ahead, RunView } from '../api/types'
import { counted } from '../book/names'

/** One threshold ahead as the crew have heard of it: what the server sends of a later one, less the
 * id of its picture, which the page finds by the challenge. */
export type Heard = Omit<Ahead, 'picture'>

/** The thresholds ahead the crew have heard of, the next first where recon found something
 * there, then each later one recon reached. */
export function heardAhead(run: RunView): Heard[] {
  const heard: Heard[] = []
  const next = run.next
  if (next !== null && next.face_up.length + next.clues.length > 0) {
    const { challenge } = next
    heard.push({
      index: next.index,
      challenge: challenge.id,
      name: challenge.name,
      face_up: next.face_up,
      clues: next.clues,
    })
  }
  heard.push(...run.ahead)
  return heard
}

/** The Read chip's count line: "2 thresholds · 1 part face-up · 3 clues". */
export function heardCount(heard: Heard[]): string {
  const parts = heard.reduce((n, one) => n + one.face_up.length, 0)
  const clues = heard.reduce((n, one) => n + one.clues.length, 0)
  return [
    counted(heard.length, 'threshold', 'thresholds'),
    counted(parts, 'part face-up', 'parts face-up'),
    counted(clues, 'clue', 'clues'),
  ]
    .filter((part) => part !== null)
    .join(' · ')
}
