// The run as the client holds it, and what the player can do to it: the catalogue and the open
// run, loaded once; a telling followed from its first event (after a reload too); each action
// wrapped with the busy flag and the server's refusals; and the loadout form, kept per threshold.
// The run the book shows is open (on the road before a threshold, at a resting place or not, or
// telling) or ended, never one passed off as the other.

import { useEffect, useMemo, useState } from 'react'

import { emptyLoadout, reconcile, type LoadoutForm } from '../challenge/loadout'
import { initialPlayback, playback, type Playback } from '../episode/playback'
import {
  currentRun,
  endRun,
  exchangeItem,
  followTelling,
  getCatalogue,
  getRun,
  setOut,
  startRun,
  takeAction,
  wordsOf,
} from './client'
import type {
  Catalogue,
  NewRunRequest,
  RestActionRequest,
  RunEnd,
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

/** A run still on the road: before its next threshold (at a resting place or not), or telling
 * it. */
export type OpenRun = RunView & { phase: 'road' | 'telling'; next: ThresholdView }

/** A run whose road is over. */
export type EndedRun = RunView & { phase: 'ended'; end: RunEnd }

export function isOpen(run: RunView): run is OpenRun {
  return run.phase !== 'ended' && run.next !== null
}

export function isEnded(run: RunView): run is EndedRun {
  return run.phase === 'ended' && run.end !== null
}

/** What the book shows: an open run or an ended one. */
export interface BookData extends RunData {
  run: OpenRun | EndedRun
}

/** The book open on a run still on the road, as its Resting place, Challenge, crew, Items,
 * Rites & Customs and live episode spreads read it. */
export type OpenBook = BookData & { run: OpenRun }

/** The book open on a run whose road is over. */
export type EndedBook = BookData & { run: EndedRun }

export function isBook(data: RunData): data is BookData {
  return data.run !== null && (isOpen(data.run) || isEnded(data.run))
}

/** Each resolves to whether the server took it. */
export interface BookActions {
  /** Takes an action at the resting place the crew stand at. */
  rest: (request: RestActionRequest) => Promise<boolean>
  exchange: (member: string, item: string | null) => Promise<boolean>
  setOut: (request: SetOutRequest) => Promise<boolean>
  changeLoadout: (form: LoadoutForm) => void
  /** After a telling, told or untold: the run before its next threshold. */
  goOn: () => void
  begin: (request: NewRunRequest) => Promise<boolean>
  /** After the run's end: the crew pick again. */
  beginAgain: () => void
  /** Ends the open run on the server, then shows the crew pick; refused while a threshold is
   * told. */
  beginAnew: () => Promise<boolean>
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
      .catch((error: unknown) => setFailure(wordsOf(error).join('; ')))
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
          .catch((error: unknown) => setFailure(wordsOf(error).join('; ')))
      },
    )
  }, [following])

  function showRun(next: RunView | null) {
    setLoaded((current) => (current ? { ...current, run: next } : current))
    setTold(initialPlayback)
    setProblems(NO_PROBLEMS)
  }

  /** Takes an action on the server and shows the run it answers with (null: the crew pick). */
  async function act(action: () => Promise<RunView | null>): Promise<boolean> {
    setBusy(true)
    setProblems(NO_PROBLEMS)
    try {
      showRun(await action())
      return true
    } catch (error) {
      setProblems(wordsOf(error))
      return false
    } finally {
      setBusy(false)
    }
  }

  const threshold = run === null ? '' : `${run.id}:${run.position}`
  // An exchange, or paying at a resting place with what they carry, can empty a forward member's
  // hand; the form then carries nothing for them.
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
    rest: (request) => act(() => takeAction(id, request)),
    exchange: (member, item) => act(() => exchangeItem(id, member, item)),
    setOut: (request) => act(() => setOut(id, request)),
    changeLoadout: (changed) => setLoadout({ threshold, form: changed }),
    goOn: () => showRun(told.after ?? run),
    begin: (request) => act(() => startRun(request)),
    beginAgain: () => showRun(null),
    // A run ended this way shows no run end: the player asked to leave it.
    beginAnew: () =>
      act(async () => {
        await endRun(id)
        return null
      }),
  }

  return { failure, data, actions }
}
