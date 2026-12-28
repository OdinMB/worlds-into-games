// The run as the client holds it, and what the player can do to it: the run this browser remembers,
// opened once, or none; and each action, with the busy flag and the words the book shows for it.
// What became of a failed action is settle's, the telling of the run on show useTelling's, and the
// loadout form useLoadout's. The run the book shows is open (on the road before a threshold, at a
// resting place or not, or telling) or ended, never one passed off as the other.

import { useEffect, useEffectEvent, useMemo, useState } from 'react'

import type { LoadoutForm } from '../challenge/loadout'
import { useLoadout } from '../challenge/useLoadout'
import type { Playback } from '../episode/playback'
import { SLOW_TO_STIR, useServer } from './awake'
import { catalogue } from './catalogue'
import { endRun, exchangeItem, setOut, startRun, takeAction, wordsOf } from './client'
import { keepAwake } from './keepAwake'
import { forgetRun, keepRun, ownRun } from './ownRun'
import { reopen } from './reopen'
import { changeTaken, differs, endTaken, setOutTaken, type Taken } from './reread'
import { settle } from './settle'
import type {
  Catalogue,
  NewRunRequest,
  RestActionRequest,
  RunEnd,
  RunView,
  SetOutRequest,
  ThresholdView,
} from './types'
import { useTelling } from './useTelling'

/** Everything the book shows, the same object until something in it changes. */
export interface RunData {
  catalogue: Catalogue
  /** The run on show, or null before one begins. */
  run: RunView | null
  /** What the book shows of the telling under way. */
  playback: Playback
  /** The loadout set for the threshold ahead. */
  form: LoadoutForm
  /** An action is with the server. */
  busy: boolean
  /** Why the last action was not taken, until the next action or turn, or that an action waits on
   * a server asleep. */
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

const NO_PROBLEMS: string[] = []
const WAITING = [SLOW_TO_STIR]
const NOT_FOUND = [
  'The book could not find your place on the road. Choose a new crew, or reload the page to look again.',
]

/** The run and what the player can do to it; `data` is null only while the run this browser
 * remembers is being opened. */
export function useRun(): { data: RunData | null; actions: BookActions } {
  const [remembered] = useState(ownRun)
  const [opening, setOpening] = useState(remembered !== null)
  const [run, setRun] = useState<RunView | null>(null)
  const [busy, setBusy] = useState(false)
  const [problems, setProblems] = useState<string[]>(NO_PROBLEMS)
  const [form, changeLoadout] = useLoadout(run)
  const server = useServer()

  /** Shows a run, or with null the crew pick, the run before it forgotten. */
  function showRun(next: RunView | null) {
    const before = run?.id ?? remembered
    if (next === null && before !== null) forgetRun(before)
    setRun(next)
    setOpening(false)
    setProblems(NO_PROBLEMS)
  }

  /** Shows the crew pick because the run cannot be read. It stays remembered: a server put right
   * gives it back on a reload, and beginning a new run takes its place. */
  function showNotFound() {
    setRun(null)
    setOpening(false)
    setProblems(NOT_FOUND)
  }

  const showOpened = useEffectEvent(showRun)
  const showUnopened = useEffectEvent(showNotFound)
  useEffect(() => {
    if (remembered === null) return
    let over = false
    reopen(remembered).then(
      (found) => {
        if (!over) showOpened(found)
      },
      () => {
        if (!over) showUnopened()
      },
    )
    return () => {
      over = true
    }
  }, [remembered])

  const playback = useTelling(run, { onRun: showRun, onUnreadable: showNotFound })

  // Reading an episode, or thinking over a loadout, sends the server nothing for a long while.
  const open = run !== null && isOpen(run)
  useEffect(() => (open ? keepAwake() : undefined), [open])

  // A refusal stays on show until the book turns.
  useEffect(() => {
    const clear = () => setProblems(NO_PROBLEMS)
    window.addEventListener('hashchange', clear)
    return () => window.removeEventListener('hashchange', clear)
  }, [])

  /** Takes an action on the server and shows the run it answers with (null: the crew pick). One
   * that fails is settled (settle.ts): the run is shown as it now stands, and `taken` tells
   * whether the action was taken after all. */
  async function act(
    action: () => Promise<RunView | null>,
    taken: Taken = changeTaken,
  ): Promise<boolean> {
    const held = run
    setBusy(true)
    setProblems(NO_PROBLEMS)
    try {
      showRun(await action())
      return true
    } catch (error) {
      if (held !== null) {
        const settled = await settle(held, error, taken)
        if (settled.run === null || differs(held, settled.run)) showRun(settled.run)
        if (settled.taken) return true
      }
      // after showing a run, which clears them
      setProblems(wordsOf(error))
      return false
    } finally {
      setBusy(false)
    }
  }

  const waiting = busy && run !== null && server === 'waking'
  const data = useMemo<RunData | null>(
    () =>
      opening
        ? null
        : { catalogue, run, playback, form, busy, problems: waiting ? WAITING : problems },
    [opening, run, playback, form, busy, waiting, problems],
  )

  const { id, position } = run ?? { id: '', position: 0 }
  const actions: BookActions = {
    rest: (request) => act(() => takeAction(id, request)),
    exchange: (member, item) => act(() => exchangeItem(id, member, item)),
    setOut: (request) => act(() => setOut(id, position, request), setOutTaken),
    changeLoadout,
    goOn: () => showRun(playback.after ?? run),
    begin: (request) =>
      act(async () => {
        const begun = await startRun(request)
        keepRun(begun.id)
        return begun
      }),
    beginAgain: () => showRun(null),
    // A run ended this way shows no run end: the player asked to leave it.
    beginAnew: () =>
      act(async () => {
        await endRun(id)
        return null
      }, endTaken),
  }

  return { data, actions }
}
