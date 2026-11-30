// A crossed threshold's episode drawn again, from History: the live telling's own step and told
// pages, given the stored episode told whole and where its spreads lead (Read on to its next
// step, the told page back to the History spread it came from). Its steps show whole, nothing
// gated; a tap turns to a long step's next leaf, then its next step, as live. It changes nothing
// and offers nothing to change. While the episode loads its left page shows a plain placard, and
// the server's words if it cannot be read; the right page leads back to History meanwhile.

import type { BookData } from '../api/useRun'
import { Page } from '../book/Book'
import { Ticket } from '../book/controls'
import { names } from '../book/names'
import { Placard } from '../book/paper'
import { historyOf, toHash, type PastRoute } from '../book/route'
import { StepLeft, StepRight, ToldLeft, ToldRight, type Episode } from '../episode/EpisodeSpreads'
import type { Reading } from '../episode/useReader'
import { usePast, type Past } from './usePast'

interface PastPage {
  data: BookData
  route: PastRoute
  /** The reader's snapshot of the re-read step on show: everything shown, its leaves as read. */
  reading: Reading
}

const TURNING = 'The pages are turning…'

function backTo(data: BookData, route: PastRoute): string {
  return toHash(historyOf(route, data.run.history.length))
}

function episodeOf({ data, route, reading }: PastPage, past: Extract<Past, { kind: 'read' }>): Episode {
  return {
    reading,
    challenge: past.view.challenge,
    playback: past.playback,
    links: {
      to: (part) => toHash({ kind: 'past', crossing: route.crossing, part }),
      foot: { kind: 'back', href: backTo(data, route) },
    },
    committed: null,
    crossing: data.run.history[route.crossing - 1] ?? null,
  }
}

export function PastLeft(page: PastPage) {
  const { data, route } = page
  const past = usePast(data.run.id, route.crossing)
  if (past.kind !== 'read') {
    return (
      <Page side="l" view="history">
        <Placard className="entry past-wait">
          <p className="read-s" tabIndex={-1} data-start>
            {past.kind === 'loading' ? TURNING : past.problems.join(' ')}
          </p>
        </Placard>
      </Page>
    )
  }
  const episode = episodeOf(page, past)
  const named = names(data.catalogue)
  return route.part.kind === 'step' ? (
    <StepLeft episode={episode} named={named} n={route.part.n} />
  ) : (
    <ToldLeft episode={episode} named={named} />
  )
}

export function PastRight(page: PastPage) {
  const { data, route } = page
  const past = usePast(data.run.id, route.crossing)
  if (past.kind !== 'read') {
    return (
      <Page side="r" view="history" foot={<Ticket href={backTo(data, route)}>Back to History</Ticket>}>
        {null}
      </Page>
    )
  }
  const episode = episodeOf(page, past)
  const named = names(data.catalogue)
  return route.part.kind === 'step' ? (
    <StepRight episode={episode} named={named} n={route.part.n} />
  ) : (
    <ToldRight episode={episode} named={named} />
  )
}
