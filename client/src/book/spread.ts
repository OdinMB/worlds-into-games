// What a spread is drawn from, and what every spread's pages are given: the run as the book holds
// it, and what the player can do to it. The Resting place, Challenge, crew, Items, Rites & Customs
// and live episode spreads are drawn only for a run still on the road (`OpenBook`); History for
// either; the run end for an ended one.

import type { ReaderView } from '../episode/reveal'
import type { BookActions, BookData, OpenBook } from './bookData'
import type { Route } from './route'

/** What a spread is drawn from: the book as it was, the route it showed, and the reader's
 * snapshot of the step on show (null on any other spread). */
export interface Spread {
  book: BookData
  route: Route
  view: ReaderView | null
}

export interface PageArgs<D extends BookData = OpenBook> {
  data: D
  actions: BookActions
}

/** While a threshold is told the Resting place's and Challenge's pages open for reading only:
 * the crew have set out. */
export function reading(data: BookData): boolean {
  return data.run.phase === 'telling'
}
