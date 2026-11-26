// The book and the game's own moves through it. The run and what the player can do to it are
// useRun's; the open spread is the URL's hash as the run resolves it (book/route.ts). The game
// turns the book itself only where the story moves on: a Set out the server took opens the first
// step, and the road going on, setting out again after an untold threshold, and a run begun open
// Camp. The crew pick and the run end stand outside the run's tabs and ignore the hash.

import { useEffect, useRef, useState } from 'react'

import { isBook, useRun, type BookActions } from './api/useRun'
import { Book } from './book/Book'
import { PageTurn } from './book/PageTurn'
import {
  CAMP,
  direction,
  drawn,
  FIRST_STEP,
  isEpisode,
  parseHash,
  resolve,
  tabOf,
  toHash,
  useRoute,
  type EpisodeRoute,
  type Route,
} from './book/route'
import { spreadPages } from './book/Spreads'
import { Tabs } from './book/Tabs'
import { RunEndPage } from './end/RunEndPage'
import { CrewPickPage } from './start/CrewPickPage'

/** A frame's route; every frame key is a route's hash. */
function routeOf(key: string): Route {
  return parseHash(key) ?? CAMP
}

function App() {
  const { failure, data, actions } = useRun()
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
      actions.goOn()
      navigate(CAMP)
    },
    begin: async (request) => {
      const taken = await actions.begin(request)
      if (taken) navigate(CAMP)
      return taken
    },
  }

  if (failure) {
    return (
      <div className="wrap">
        <p className="opening">The book will not open: {failure}</p>
      </div>
    )
  }
  if (data === null) {
    return (
      <div className="wrap">
        <p className="opening">Opening the book…</p>
      </div>
    )
  }
  if (data.run === null) {
    return (
      <CrewPickPage
        catalogue={data.catalogue}
        busy={data.busy}
        problems={data.problems}
        onBegin={(request) => void moves.begin(request)}
      />
    )
  }
  if (book === null || route === null) {
    return <RunEndPage run={data.run} catalogue={data.catalogue} onAgain={actions.beginAgain} />
  }

  const telling = book.run.phase === 'telling'
  const shown = drawn(route, book.playback)
  return (
    <Book
      tabs={<Tabs open={tabOf(shown)} challenge={telling ? toHash(lastStep) : '#challenge'} />}
    >
      <PageTurn
        frameKey={toHash(shown)}
        value={book}
        forward={(from, to) => direction(routeOf(from.key), routeOf(to.key), to.value.run) > 0}
        render={(frame) => spreadPages(routeOf(frame.key), frame.value, moves)}
      />
    </Book>
  )
}

export default App
