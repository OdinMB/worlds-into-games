// The crew pick, or the book and the game's own moves through it, or the page that waits while the
// run this browser remembers is opened. The run and what the player can do to it are useRun's; the
// open spread is the URL's hash as the run resolves it (book/route.ts), the run end and the
// re-readings of crossed thresholds included. The game turns the book itself only where the story
// moves on: a Set out the server took opens the first step; the road going on opens where `onward`
// says (the resting place a told threshold led to, Challenge after an untold one, the run's end
// after its last threshold); and a run begun opens Challenge. The crew pick stands outside the book
// and ignores the hash. The step the reader last opened, and the turn back to step 1 when the
// teller begins again, are the live telling's alone: a re-reading is its own kind of route. How far into a step the reader has read, and which of a long step's leaves is
// open, is the reader's (episode/useReader.ts, ADR-0041), held here above the page turn and given
// to the step pages of each frame by context (episode/readerContext.ts).

import { useEffect, useRef, useState } from 'react'

import { SLOW_TO_STIR } from './api/awake'
import { useRun } from './api/useRun'
import { useServer } from './api/useServer'
import { Book } from './book/Book'
import { isBook, type BookActions, type BookData } from './book/bookData'
import { PageTurn } from './book/PageTurn'
import {
  CHALLENGE,
  direction,
  drawn,
  FIRST_STEP,
  isEpisode,
  onward,
  resolve,
  spreadKey,
  tabOf,
  tabsFor,
  toHash,
  useRoute,
  type EpisodeRoute,
  type Route,
} from './book/route'
import { spreadPages } from './book/Spreads'
import { Tabs } from './book/Tabs'
import { ReaderContext } from './episode/readerContext'
import { leafTurn, type ReaderView } from './episode/reveal'
import { useReader } from './episode/useReader'
import { CrewPickPage } from './start/CrewPickPage'

function App() {
  const { data, actions } = useRun()
  // The step the reader last opened, which the Challenge tab opens while a threshold is told.
  const [lastStep, setLastStep] = useState<EpisodeRoute>(FIRST_STEP)
  const book = data !== null && isBook(data) ? data : null
  const { route, navigate } = useRoute((asked) =>
    book === null ? null : resolve(asked, book.run, lastStep),
  )
  if (route !== null && isEpisode(route) && toHash(route) !== toHash(lastStep)) setLastStep(route)

  // A retold telling begins again from its first step: a reader on a step page is turned back.
  const restarts = book?.playback.restarts ?? 0
  const seenRestarts = useRef(restarts)
  useEffect(() => {
    if (restarts > seenRestarts.current && route !== null && isEpisode(route)) navigate(FIRST_STEP)
    seenRestarts.current = restarts
  }, [restarts, route, navigate])

  const moves: BookActions = {
    ...actions,
    setOut: async (request) => {
      const taken = await actions.setOut(request)
      if (taken) navigate(FIRST_STEP)
      return taken
    },
    goOn: () => {
      const after = book?.playback.after ?? book?.run
      actions.goOn()
      navigate(after ? onward(after) : CHALLENGE)
    },
    begin: async (request) => {
      const taken = await actions.begin(request)
      if (taken) navigate(CHALLENGE)
      return taken
    },
  }

  if (data === null) return <Opening />
  if (book === null || route === null) {
    return (
      <CrewPickPage
        catalogue={data.catalogue}
        busy={data.busy}
        problems={data.problems}
        onBegin={(request) => void moves.begin(request)}
      />
    )
  }
  return (
    <ShownBook book={book} route={route} lastStep={lastStep} moves={moves} navigate={navigate} />
  )
}

/** The page while the run this browser remembers is opened, which takes a while where the server is
 * asleep. */
function Opening() {
  const server = useServer()
  return (
    <div className="wrap">
      <div className="opening" role="status">
        <p>Opening the book…</p>
        {server === 'waking' && <p>{SLOW_TO_STIR}</p>}
      </div>
    </div>
  )
}

/** What a spread is drawn from: the book as it was, the route it showed, and the reader's
 * snapshot of the step on show (null on any other spread). */
interface Spread {
  book: BookData
  route: Route
  view: ReaderView | null
}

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
 * The book on show, the run open or ended: its tabs, and the spread the route draws, turning a leaf from one spread to the
 * next. Every crew member's route is the one Crew spread (`spreadKey`, ADR-0027), so choosing a
 * member redraws its right page in place; each frame keeps the route it showed, so a turn's
 * outgoing pages draw themselves as they were. A step's later leaves are frames of their own
 * (the spread's key and the leaf), turning forward to a higher leaf and back to a lower one, and
 * each frame carries the reader's snapshot, so a reveal redraws in place and a turning frame draws
 * its beats as they were (ADR-0041). The live region outside the pages speaks each reveal.
 */
function ShownBook({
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
  const leaf = leafOf(spread)
  return (
    <Book
      tabs={
        <Tabs
          tabs={tabsFor(book.run)}
          open={tabOf(shown)}
          challenge={telling ? toHash(lastStep) : '#challenge'}
        />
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
      />
      <p className="vh" aria-live="polite">
        {said}
      </p>
    </Book>
  )
}

export default App
