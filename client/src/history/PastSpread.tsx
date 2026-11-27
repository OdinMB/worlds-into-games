// A crossed threshold's episode drawn again, from History: the live telling's own step and told
// pages, given the stored episode told whole and where its spreads lead (Read on to its next
// step, the told page back to the History spread it came from). It changes nothing and offers
// nothing to change. While the episode loads its left page shows a plain placard, and the
// server's words if it cannot be read; the right page leads back to History meanwhile.

import type { BookData } from '../api/useRun'
import { Page } from '../book/Book'
import { Ticket } from '../book/controls'
import { names } from '../book/names'
import { Placard } from '../book/paper'
import { historyOf, toHash, type PastRoute } from '../book/route'
import { StepLeft, StepRight, ToldLeft, ToldRight, type Episode } from '../episode/EpisodeSpreads'
import { usePast, type Past } from './usePast'

interface PastPage {
  data: BookData
  route: PastRoute
  folio: number
}

const TURNING = 'The pages are turning…'

function backTo(data: BookData, route: PastRoute): string {
  return toHash(historyOf(route, data.run.history.length))
}

function episodeOf(past: Extract<Past, { kind: 'read' }>, data: BookData, route: PastRoute): Episode {
  return {
    challenge: past.view.challenge,
    playback: past.playback,
    links: {
      to: (part) => toHash({ kind: 'past', crossing: route.crossing, part }),
      foot: { kind: 'back', href: backTo(data, route) },
    },
    committed: null,
  }
}

export function PastLeft({ data, route, folio }: PastPage) {
  const past = usePast(data.run.id, route.crossing)
  if (past.kind !== 'read') {
    return (
      <Page side="l" view="history" head="The Road So Far" folio={folio}>
        <Placard className="entry past-wait">
          <p className="read-s" tabIndex={-1} data-start>
            {past.kind === 'loading' ? TURNING : past.problems.join(' ')}
          </p>
        </Placard>
      </Page>
    )
  }
  const episode = episodeOf(past, data, route)
  const named = names(data.catalogue)
  return route.part.kind === 'step' ? (
    <StepLeft episode={episode} named={named} folio={folio} n={route.part.n} />
  ) : (
    <ToldLeft episode={episode} named={named} folio={folio} />
  )
}

export function PastRight({ data, route, folio }: PastPage) {
  const past = usePast(data.run.id, route.crossing)
  if (past.kind !== 'read') {
    return (
      <Page
        side="r"
        view="history"
        head="The Road So Far"
        folio={folio + 1}
        foot={<Ticket href={backTo(data, route)}>Back to History</Ticket>}
      >
        {null}
      </Page>
    )
  }
  const episode = episodeOf(past, data, route)
  const named = names(data.catalogue)
  return route.part.kind === 'step' ? (
    <StepRight episode={episode} named={named} folio={folio} n={route.part.n} />
  ) : (
    <ToldRight episode={episode} named={named} folio={folio} />
  )
}
