// The telling of the run on show: its events followed from the first (after a reload too) and
// played into what the book shows of it, and what becomes of it when the stream closes for good
// before the story's end. Then the run is read again: a telling still going on is followed on
// where it stopped; one lost to a restart, the run back before its threshold, ends untold, with
// nothing gained or lost; one that ended meanwhile is asked for once more, as the server keeps a
// story until the next Set out or until 200 newer ones have ended (ADR-0070), before the run after
// it is shown without it.

import { useEffect, useEffectEvent, useState } from 'react'

import { initialPlayback, playback, type Playback } from '../episode/playback'
import { followTelling } from './client'
import { reopen } from './reopen'
import { standing } from './reread'
import type { RunView, TellingEvent } from './types'

/** Before the stream is asked for again, so that one that closes at once is never asked for in a
 * tight loop. */
const AGAIN_MS = 1000

interface WhenGone {
  /** Another run is to be shown in place of the one told; null where it is over for this
   * browser. */
  onRun: (run: RunView | null) => void
  /** The run could not be read again. */
  onUnreadable: () => void
}

/** Whether the story the server holds for `fresh` can still be the one of the threshold at
 * `position`: not once a later Set out (another tab's) has put its own in its place. */
function mayHoldStory(fresh: RunView, position: number): boolean {
  return fresh.phase !== 'telling' && fresh.position <= position + 1
}

/** What the book shows of the telling of `run`, the run on show: empty until its first event, and
 * empty again as soon as another run is shown. */
export function useTelling(run: RunView | null, whenGone: WhenGone): Playback {
  const [told, setTold] = useState<{ run: RunView | null; playback: Playback }>({
    run: null,
    playback: initialPlayback,
  })
  const showRun = useEffectEvent(whenGone.onRun)
  const showUnreadable = useEffectEvent(whenGone.onUnreadable)

  useEffect(() => {
    if (run === null || run.phase !== 'telling') return
    const { id, position } = run
    /** The number of the last event heard. */
    let seen = 0
    /** The story of a threshold already crossed has been asked for once more. */
    let askedOnceMore = false
    /** Another run is on show, or the page is gone. */
    let over = false
    let stop = () => {}
    let timer: ReturnType<typeof setTimeout> | undefined

    function hear(event: TellingEvent): void {
      setTold((held) => ({
        run,
        playback: playback(held.run === run ? held.playback : initialPlayback, event),
      }))
    }

    function follow(): void {
      const from = seen
      stop = followTelling(
        id,
        from,
        (event, number) => {
          seen = number
          hear(event)
        },
        () => void closed(seen > from),
      )
    }

    /** The stream closed for good; `brought` where it had anything new. */
    async function closed(brought: boolean): Promise<void> {
      const fresh = await reopen(id).catch(() => 'unreadable' as const)
      if (over) return
      if (fresh === 'unreadable') return showUnreadable()
      if (fresh === null) return showRun(null)
      const stands = standing(fresh, position)
      if (stands === 'before') {
        return hear({ name: 'untold', data: { failure: 'lost', run: fresh } })
      }
      if (stands === 'past') {
        if (!mayHoldStory(fresh, position) || (askedOnceMore && !brought)) return showRun(fresh)
        askedOnceMore = true
      }
      timer = setTimeout(follow, AGAIN_MS)
    }

    follow()
    return () => {
      over = true
      clearTimeout(timer)
      stop()
    }
  }, [run])

  return told.run === run ? told.playback : initialPlayback
}
