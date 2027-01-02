// The run as the client holds it, and what the player can do to it: the run this browser remembers,
// opened once, or none; and each action, with the busy flag and the words the book shows for it.
// What became of a failed action is settle's, the telling of the run on show useTelling's, and the
// loadout form useLoadout's; what all of it looks like to the book is book/bookData.ts.

import { useEffect, useEffectEvent, useMemo, useState } from 'react'

import { countAction } from '../analytics'
import { isOpen, type BookActions, type RunData } from '../book/bookData'
import { useLoadout } from '../challenge/useLoadout'
import { catalogue, words } from '../world/world'
import { endRun, exchangeItem, setOut, startRun, takeAction, wordsOf } from './client'
import { keepAwake } from './keepAwake'
import { forgetRun, keepRun, ownRun } from './ownRun'
import { reopen } from './reopen'
import { changeTaken, differs, endTaken, setOutTaken, type Taken } from './reread'
import { settle } from './settle'
import type { RunView } from './types'
import { useServer } from './useServer'
import { useTelling } from './useTelling'

const NO_PROBLEMS: string[] = []
const WAITING = [words.slow_to_wake]
const UNREADABLE = [words.place_lost]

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
  function showUnreadable() {
    setRun(null)
    setOpening(false)
    setProblems(UNREADABLE)
  }

  const showOpened = useEffectEvent(showRun)
  const showUnopened = useEffectEvent(showUnreadable)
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

  const playback = useTelling(run, { onRun: showRun, onUnreadable: showUnreadable })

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
    goOn: () => {
      const after = playback.after
      const game = import.meta.env.WORLD
      // Counted as the player goes on, so once a telling: an untold one adds nothing to the history.
      if (run?.history.length === 0 && after?.history.length === 1) countAction('First encounter played', { game })
      if (after?.end) countAction('Run finished', { game, ending: after.end.reason })
      showRun(after ?? run)
    },
    begin: (request) =>
      act(async () => {
        const begun = await startRun(request)
        keepRun(begun.id)
        countAction('Run started', { game: import.meta.env.WORLD })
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
