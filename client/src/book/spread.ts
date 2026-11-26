// What every spread's pages are given: the run as the book holds it, what the player can do to
// it, and the left page's number (the right page is the next).

import type { BookActions, BookData } from '../api/useRun'

export interface PageArgs {
  data: BookData
  actions: BookActions
  folio: number
}

/** While a threshold is told the night's pages open for reading only: the night is over. */
export function reading(data: BookData): boolean {
  return data.run.phase === 'telling'
}
