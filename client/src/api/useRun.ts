// The run as the client holds it, and what the player can do to it: the catalogue and the open
// run, loaded once; a telling followed from its first event (after a reload too); each action
// wrapped with the busy flag and the server's refusals; and the loadout form, kept per threshold.

import { useEffect, useMemo, useState } from 'react'

import { emptyLoadout, reconcile, type LoadoutForm } from '../challenge/loadout'
import { initialPlayback, playback, type Playback } from '../episode/playback'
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
} from './client'
import type {
  Catalogue,
  JobRequest,
  NewRunRequest,
  Night,
  RunView,
  SetOutRequest,
  ThresholdView,
} from './types'

/** Everything the book shows, the same object until something in it changes. */
export interface RunData {
  catalogue: Catalogue
  /** The open run, or null before one begins. */
  run: RunView | null
  /** What the book shows of the telling under way. */
  playback: Playback
  /** The loadout set for the threshold ahead. */
  form: LoadoutForm
  /** An action is with the server. */
  busy: boolean
  /** The server's words for the last action it refused, until the next action or turn. */
  problems: string[]
}

/** A run the book is open on: at a night, or telling the threshold after it. */
export type OpenRun = RunView & { next: ThresholdView; night: Night }

export interface BookData extends RunData {
  run: OpenRun
}

export function isBook(data: RunData): data is BookData {
  const { run } = data
  return run !== null && run.phase !== 'ended' && run.next !== null && run.night !== null
}

/** Each resolves to whether the server took it. */
export interface BookActions {
  job: (request: JobRequest) => Promise<boolean>
  ask: (member: string) => Promise<boolean>
  exchange: (member: string, item: string | null) => Promise<boolean>
  setOut: (request: SetOutRequest) => Promise<boolean>
  changeLoadout: (form: LoadoutForm) => void
  /** After a telling, told or untold: the run at its next night. */
  goOn: () => void
  begin: (request: NewRunRequest) => Promise<boolean>
  /** After the run's end: the crew pick again. */
  beginAgain: () => void
}

function problemsOf(error: unknown): string[] {
  if (error instanceof Refused) return error.problems
  return [error instanceof Error ? error.message : String(error)]
}

type Loaded = { catalogue: Catalogue; run: RunView | null }

const NO_PROBLEMS: string[] = []

export function useRun(): { failure: string | null; data: RunData | null; actions: BookActions } {
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const [failure, setFailure] = useState<string | null>(null)
  const [told, setTold] = useState<Playback>(initialPlayback)
  const [busy, setBusy] = useState(false)
  const [problems, setProblems] = useState<string[]>(NO_PROBLEMS)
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

  // A refusal stays on show until the book turns.
  useEffect(() => {
    const clear = () => setProblems(NO_PROBLEMS)
    window.addEventListener('hashchange', clear)
    return () => window.removeEventListener('hashchange', clear)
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
    setProblems(NO_PROBLEMS)
  }

  async function act(action: () => Promise<RunView>): Promise<boolean> {
    setBusy(true)
    setProblems(NO_PROBLEMS)
    try {
      showRun(await action())
      return true
    } catch (error) {
      setProblems(problemsOf(error))
      return false
    } finally {
      setBusy(false)
    }
  }

  const threshold = run === null ? '' : `${run.id}:${run.position}`
  // An exchange can empty a forward member's hand; the form then carries nothing for them.
  const form = useMemo(
    () =>
      reconcile(loadout.threshold === threshold ? loadout.form : emptyLoadout, run?.crew ?? []),
    [loadout, threshold, run],
  )

  const data = useMemo<RunData | null>(
    () =>
      loaded === null
        ? null
        : { catalogue: loaded.catalogue, run, playback: told, form, busy, problems },
    [loaded, run, told, form, busy, problems],
  )

  const id = run?.id ?? ''
  const actions: BookActions = {
    job: (request) => act(() => assignJob(id, request)),
    ask: (member) => act(() => askMember(id, member)),
    exchange: (member, item) => act(() => exchangeItem(id, member, item)),
    setOut: (request) => act(() => setOut(id, request)),
    changeLoadout: (changed) => setLoadout({ threshold, form: changed }),
    goOn: () => showRun(told.told?.run ?? told.untold?.run ?? run),
    begin: (request) => act(() => startRun(request)),
    beginAgain: () => showRun(null),
  }

  return { failure, data, actions }
}
