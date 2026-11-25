import { useEffect, useState } from 'react'

import {
  currentRun,
  followTelling,
  getCatalogue,
  getRun,
  Refused,
  setOut,
  startRun,
} from './api/client'
import type { Catalogue, NewRunRequest, RunView, SetOutRequest } from './api/types'
import { Spread } from './book/Spread'
import { ChallengePage } from './challenge/ChallengePage'
import { emptyLoadout, type LoadoutForm } from './challenge/loadout'
import { LoadoutPage } from './challenge/LoadoutPage'
import { EpisodePages } from './episode/EpisodePages'
import { initialPlayback, playback, type Playback } from './episode/playback'
import { CrewPickPage } from './start/CrewPickPage'

type Loaded = { catalogue: Catalogue; run: RunView | null }

function problemsOf(error: unknown): string[] {
  if (error instanceof Refused) return error.problems
  return [error instanceof Error ? error.message : String(error)]
}

function App() {
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const [failure, setFailure] = useState<string | null>(null)
  const [told, setTold] = useState<Playback>(initialPlayback)
  const [busy, setBusy] = useState(false)
  const [problems, setProblems] = useState<string[]>([])
  // The loadout set for one run's threshold; a new threshold starts from an empty one.
  const [loadout, setLoadout] = useState<{ threshold: string; form: LoadoutForm }>({
    threshold: '',
    form: emptyLoadout,
  })

  useEffect(() => {
    Promise.all([getCatalogue(), currentRun()])
      .then(([catalogue, run]) => setLoaded({ catalogue, run }))
      .catch((error: unknown) => setFailure(problemsOf(error).join('; ')))
  }, [])

  const run = loaded?.run ?? null
  const following = run !== null && run.phase === 'telling' ? run.id : null

  // A run being told is followed from its first event, after a reload too.
  useEffect(() => {
    if (following === null) return
    return followTelling(
      following,
      (event) => setTold((state) => playback(state, event)),
      () => {
        getRun(following)
          .then((fresh) => showRun(fresh))
          .catch((error: unknown) => setFailure(problemsOf(error).join('; ')))
      },
    )
  }, [following])

  function showRun(next: RunView | null) {
    setLoaded((current) => (current ? { ...current, run: next } : current))
    setTold(initialPlayback)
    setProblems([])
  }

  async function act(action: () => Promise<RunView>) {
    setBusy(true)
    setProblems([])
    try {
      showRun(await action())
    } catch (error) {
      setProblems(problemsOf(error))
    } finally {
      setBusy(false)
    }
  }

  if (failure) return <p className="p-6 text-terracotta">The book will not open: {failure}</p>
  if (loaded === null) return <p className="p-6">Opening the book…</p>
  const { catalogue } = loaded

  if (run === null) {
    return (
      <CrewPickPage
        catalogue={catalogue}
        busy={busy}
        problems={problems}
        onBegin={(request: NewRunRequest) => act(() => startRun(request))}
      />
    )
  }

  if (run.phase === 'telling') {
    return (
      <EpisodePages
        playback={told}
        run={run}
        catalogue={catalogue}
        onGoOn={() => showRun(told.told?.run ?? told.untold?.run ?? run)}
      />
    )
  }

  if (run.phase === 'ended' || run.next === null) {
    const at = run.history.find((entry) => entry.index === run.end?.at)?.name
    return (
      <Spread
        left={
          <p className="text-xl">
            {run.end?.reason === 'arrived'
              ? 'The caravan reaches the city before the gates close.'
              : `Too few can walk on. The road ends at ${at ?? 'the last threshold'}.`}
          </p>
        }
        right={
          <button
            type="button"
            onClick={() => showRun(null)}
            className="rounded bg-terracotta px-4 py-2 text-sand"
          >
            Begin a new run
          </button>
        }
      />
    )
  }

  const threshold = `${run.id}:${run.position}`
  return (
    <Spread
      left={<ChallengePage threshold={run.next} roadLength={run.road_length} />}
      right={
        <LoadoutPage
          run={run}
          catalogue={catalogue}
          form={loadout.threshold === threshold ? loadout.form : emptyLoadout}
          onChange={(form) => setLoadout({ threshold, form })}
          busy={busy}
          problems={problems}
          onSetOut={(request: SetOutRequest) => act(() => setOut(run.id, request))}
        />
      }
    />
  )
}

export default App
