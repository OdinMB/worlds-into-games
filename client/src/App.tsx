// The crew pick, or the book and the game's own moves through it, or the page that waits while the
// run this browser remembers is opened. The run and what the player can do to it are useRun's; the
// open spread is the URL's hash as the run resolves it (book/route.ts), the run end and the
// re-readings of crossed thresholds included, and book/ShownBook.tsx draws it. The game turns the
// book itself only where the story moves on: a Set out the server took opens the first step; the
// road going on opens where `onward` says (the resting place a told threshold led to, Challenge
// after an untold one, the run's end after its last threshold); and a run begun opens Challenge.
// The crew pick stands outside the book and ignores the hash. The step the reader last opened, and
// the turn back to step 1 when the teller begins again, are the live telling's alone: a re-reading
// is its own kind of route. The music follows the spread asked for (audio/track.ts), the crew pick
// included, so it is set here, as is the sound of setting out, once the server has taken it.

import { useEffect, useRef, useState } from 'react'

import { useRun } from './api/useRun'
import { useServer } from './api/useServer'
import type { Track } from './audio/files'
import { player } from './audio/player'
import { trackFor } from './audio/track'
import { isBook, type BookActions } from './book/bookData'
import {
  CHALLENGE,
  FIRST_STEP,
  isEpisode,
  onward,
  resolve,
  toHash,
  useRoute,
  type EpisodeRoute,
} from './book/route'
import { ShownBook } from './book/ShownBook'
import { CrewPickPage } from './start/CrewPickPage'
import { words } from './world/world'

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

  const track = useRef<Track | null>(null)
  const opening = data === null
  useEffect(() => {
    if (opening) return
    track.current = trackFor(route, track.current)
    player.playTrack(track.current)
  }, [opening, route])

  const moves: BookActions = {
    ...actions,
    setOut: async (request) => {
      const taken = await actions.setOut(request)
      if (taken) {
        player.play({ kind: 'set-out' })
        navigate(FIRST_STEP)
      }
      return taken
    },
    goOn: () => {
      const after = book?.playback.after ?? book?.run
      actions.goOn()
      navigate(after ? onward(after) : CHALLENGE)
    },
    begin: async (request) => {
      const taken = await actions.begin(request)
      if (taken) {
        player.play({ kind: 'set-out' })
        navigate(CHALLENGE)
      }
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
        {server === 'waking' && <p>{words.slow_to_wake}</p>}
      </div>
    </div>
  )
}

export default App
