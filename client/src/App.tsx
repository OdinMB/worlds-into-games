import { useEffect, useState } from 'react'

import {
  askMember,
  assignJob,
  currentRun,
  exchangeItem,
  followTelling,
  getCatalogue,
  getRun,
  Refused,
  setOut,
  startRun,
} from './api/client'
import type { Catalogue, JobRequest, NewRunRequest, RunView, SetOutRequest } from './api/types'
import { Spread } from './book/Spread'
import { Tabs, type Tab } from './book/Tabs'
import { CampPage } from './camp/CampPage'
import { ChallengePage } from './challenge/ChallengePage'
import { emptyLoadout, reconcile, type LoadoutForm } from './challenge/loadout'
import { LoadoutPage } from './challenge/LoadoutPage'
import { RunEndPage } from './end/RunEndPage'
import { EpisodePages } from './episode/EpisodePages'
import { initialPlayback, playback, type Playback } from './episode/playback'
import { HistoryList } from './history/HistoryList'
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
  // The tab open at one run's night; each new night opens on Camp.
  const [tab, setTab] = useState<{ threshold: string; tab: Tab }>({ threshold: '', tab: 'camp' })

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

  if (run.phase === 'ended' || run.next === null || run.night === null) {
    return <RunEndPage run={run} catalogue={catalogue} onAgain={() => showRun(null)} />
  }

  const threshold = `${run.id}:${run.position}`
  const open = tab.threshold === threshold ? tab.tab : 'camp'
  // An exchange can empty a forward member's hand; the form then carries nothing for them.
  const form = reconcile(loadout.threshold === threshold ? loadout.form : emptyLoadout, run.crew)
  const onJob = (request: JobRequest) => act(() => assignJob(run.id, request))
  const onExchange = (member: string, item: string | null) =>
    act(() => exchangeItem(run.id, member, item))

  return (
    <>
      <Tabs current={open} onSelect={(next) => setTab({ threshold, tab: next })} />
      {open === 'camp' && (
        <CampPage
          run={run}
          night={run.night}
          catalogue={catalogue}
          busy={busy}
          problems={problems}
          onJob={onJob}
          onAsk={(member) => act(() => askMember(run.id, member))}
          onExchange={onExchange}
        />
      )}
      {open === 'challenge' && (
        <Spread
          left={
            <ChallengePage
              threshold={run.next}
              run={run}
              catalogue={catalogue}
              busy={busy}
              onJob={onJob}
            />
          }
          right={
            <LoadoutPage
              run={run}
              catalogue={catalogue}
              form={form}
              onChange={(changed) => setLoadout({ threshold, form: changed })}
              busy={busy}
              problems={problems}
              onSetOut={(request: SetOutRequest) => act(() => setOut(run.id, request))}
              onExchange={onExchange}
            />
          }
        />
      )}
      {open === 'history' && (
        <Spread
          left={
            <>
              <h2 className="text-2xl font-bold">The road so far</h2>
              <HistoryList history={run.history} catalogue={catalogue} />
            </>
          }
          right={null}
        />
      )}
    </>
  )
}

export default App
