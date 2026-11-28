// What every spread's pages are given: the run as the book holds it, and what the player can do
// to it. The Resting place, Challenge, crew, Items, Rites & Customs and live episode spreads are
// drawn only for a run still on the road (`OpenBook`); History for either; the run end for an
// ended one.

import type { BookActions, BookData, OpenBook } from '../api/useRun'

export interface PageArgs<D extends BookData = OpenBook> {
  data: D
  actions: BookActions
}

/** While a threshold is told the Resting place's and Challenge's pages open for reading only:
 * the crew have set out. */
export function reading(data: BookData): boolean {
  return data.run.phase === 'telling'
}
