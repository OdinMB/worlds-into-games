// Which telling the book shows, so that what is kept of one is never taken for the next one's. The
// run's object names it, as it does in api/useTelling.ts, whose playback starts afresh for each: a
// Set out after a lost story stands at the same threshold of the same run with nothing retold
// either, so the run's id, its position and the restarts alone would take it for the lost one.

import type { RunView } from '../api/types'
import type { BookData } from '../book/bookData'

export interface LiveTelling {
  run: RunView
  /** How often the teller has begun it again. */
  restarts: number
}

export function tellingOf(book: BookData): LiveTelling {
  return { run: book.run, restarts: book.playback.restarts }
}

export function sameTelling(a: LiveTelling, b: LiveTelling): boolean {
  return a.run === b.run && a.restarts === b.restarts
}
