// The book on show, the run open or ended: its tabs and the spread the route draws, a leaf turning
// from one spread to the next. How far into a step the reader has read, and which of a long step's
// leaves is open, is the reader's (episode/useReader.ts, ADR-0041), held here above the page turn and
// given to the step pages of each frame by context (episode/readerContext.ts). What sounds as the
// pages turn and come to lie open is audio/useBookSounds.ts's.

import { useState } from 'react'

import { useBookSounds } from '../audio/useBookSounds'
import { ReaderContext } from '../episode/readerContext'
import { leafTurn, type ReaderView } from '../episode/reveal'
import { useReader } from '../episode/useReader'
import { GearButton } from '../settings/GearButton'
import { Book } from './Book'
import type { BookActions, BookData } from './bookData'
import { PageTurn } from './PageTurn'
import { direction, drawn, spreadKey, tabOf, tabsFor, toHash, type EpisodeRoute, type Route } from './route'
import type { Spread } from './spread'
import { spreadPages } from './Spreads'
import { Tabs } from './Tabs'

/** The spread on show as one value that keeps its identity while neither the book, the route's
 * hash nor the reader's snapshot changes: PageTurn redraws in place on every new value, and the
 * route is a new object on every render. */
function useSpread(book: BookData, route: Route, view: ReaderView | null): Spread {
  const [spread, setSpread] = useState<Spread>({ book, route, view })
  if (spread.book === book && toHash(spread.route) === toHash(route) && spread.view === view) {
    return spread
  }
  const next = { book, route, view }
  setSpread(next)
  return next
}

/** The leaf of its step a frame draws: 1 but on a long step's later leaves. */
function leafOf(spread: Spread): number {
  return spread.view?.leaf ?? 1
}

/**
 * Every crew member's route is the one Crew spread (`spreadKey`, ADR-0027), so choosing a member
 * redraws its right page in place; each frame keeps the route it showed, so a turn's outgoing pages
 * draw themselves as they were. A step's later leaves are frames of their own (the spread's key and
 * the leaf), turning forward to a higher leaf and back to a lower one, and each frame carries the
 * reader's snapshot, so a reveal redraws in place and a turning frame draws its beats as they were
 * (ADR-0041). The live region outside the pages speaks each reveal.
 */
export function ShownBook({
  book,
  route,
  lastStep,
  moves,
  navigate,
}: {
  book: BookData
  route: Route
  lastStep: EpisodeRoute
  moves: BookActions
  navigate: (to: Route) => void
}) {
  const telling = book.run.phase === 'telling'
  const shown = drawn(route, book.playback)
  const { reading, said } = useReader(book, shown, navigate)
  const spread = useSpread(book, shown, reading.view)
  const { onTurn, onLanded } = useBookSounds()
  const leaf = leafOf(spread)
  return (
    <Book
      tabs={
        <Tabs
          tabs={tabsFor(book.run)}
          open={tabOf(shown)}
          challenge={telling ? toHash(lastStep) : '#challenge'}
        >
          {book.run.phase === 'ended' && <GearButton />}
        </Tabs>
      }
    >
      <PageTurn
        frameKey={leaf > 1 ? `${spreadKey(shown)}·${leaf}` : spreadKey(shown)}
        value={spread}
        forward={(from, to) =>
          leafTurn(
            { key: spreadKey(from.value.route), leaf: leafOf(from.value) },
            { key: spreadKey(to.value.route), leaf: leafOf(to.value) },
          ) ?? direction(from.value.route, to.value.route, to.value.book.run) > 0
        }
        render={(frame) => {
          // each frame's step pages read the reader with the snapshot that frame carries
          const reader = { ...reading, view: frame.value.view }
          const pages = spreadPages(frame.value.route, frame.value.book, moves)
          return {
            left: <ReaderContext.Provider value={reader}>{pages.left}</ReaderContext.Provider>,
            right: <ReaderContext.Provider value={reader}>{pages.right}</ReaderContext.Provider>,
          }
        }}
        onTurn={onTurn}
        onLanded={onLanded}
      />
      <p className="vh" aria-live="polite">
        {said}
      </p>
    </Book>
  )
}
