// What every spread's pages are given: the run as the book holds it, what the player can do to
// it, and the left page's number (the right page is the next). The Challenge, Camp, crew and
// live episode spreads are drawn only for a run still on the road (`OpenBook`); History for
// either; the run end for an ended one.

import type { BookActions, BookData, OpenBook } from '../api/useRun'

export interface PageArgs<D extends BookData = OpenBook> {
  data: D
  actions: BookActions
  folio: number
}

/** While a threshold is told the night's pages open for reading only: the night is over. */
export function reading(data: BookData): boolean {
  return data.run.phase === 'telling'
}
