// The one switch from an open route to its spread's two pages. The run is narrowed once here: a
// run still on the road opens its Challenge, Camp, crew and live episode spreads, which read its
// threshold ahead and night; an ended one only History, its re-readings and the run end.

import type { SetOutRequest } from '../api/types'
import {
  isEnded,
  type BookActions,
  type BookData,
  type EndedBook,
  type OpenBook,
} from '../api/useRun'
import { CampLeft, CampRight } from '../camp/CampSpread'
import { toSetOutRequest, type LoadoutForm } from '../challenge/loadout'
import { ChallengeLeft, ChallengeRight } from '../challenge/ChallengeSpread'
import { CrewLeft, CrewRight } from '../crew/CrewSpread'
import { EndLeft, EndRight } from '../end/EndSpread'
import { StepLeft, StepRight, ToldLeft, ToldRight, type Episode } from '../episode/EpisodeSpreads'
import { HistoryLeft, HistoryRight } from '../history/HistorySpread'
import { PastLeft, PastRight } from '../history/PastSpread'
import { names } from './names'
import type { SpreadPages } from './PageTurn'
import { folio, toHash, type PastRoute, type Route } from './route'

export function spreadPages(route: Route, data: BookData, actions: BookActions): SpreadPages {
  const { run } = data
  return isEnded(run)
    ? endedSpread(route, { ...data, run }, actions)
    : openSpread(route, { ...data, run }, actions)
}

/** The spreads either run opens: History and its re-readings. */
function historySpread(
  route: Extract<Route, { kind: 'history' }> | PastRoute,
  data: BookData,
  actions: BookActions,
): SpreadPages {
  const page = { data, actions, folio: folio(route, data.run) }
  if (route.kind === 'past') {
    return {
      left: <PastLeft data={data} route={route} folio={page.folio} />,
      right: <PastRight data={data} route={route} folio={page.folio} />,
    }
  }
  return {
    left: <HistoryLeft {...page} page={route.page} />,
    right: <HistoryRight {...page} page={route.page} />,
  }
}

function endedSpread(route: Route, data: EndedBook, actions: BookActions): SpreadPages {
  if (route.kind === 'history' || route.kind === 'past') return historySpread(route, data, actions)
  // Every other route opens the run end once the run has ended (`resolve`).
  const page = { data, actions, folio: folio({ kind: 'end' }, data.run) }
  return { left: <EndLeft {...page} />, right: <EndRight {...page} /> }
}

/** The loadout as sent, which the wait shows; null when nobody is in it, as after a reload. */
function committed(form: LoadoutForm): SetOutRequest | null {
  return form.forward.some((slot) => slot !== null) ? toSetOutRequest(form) : null
}

function liveEpisode(data: OpenBook, actions: BookActions): Episode {
  return {
    challenge: data.run.next.challenge,
    playback: data.playback,
    links: { to: toHash, foot: { kind: 'go-on', goOn: actions.goOn } },
    committed: committed(data.form),
  }
}

function openSpread(route: Route, data: OpenBook, actions: BookActions): SpreadPages {
  const page = { data, actions, folio: folio(route, data.run) }
  const named = names(data.catalogue)
  switch (route.kind) {
    case 'history':
    case 'past':
      return historySpread(route, data, actions)
    case 'challenge':
      return { left: <ChallengeLeft {...page} />, right: <ChallengeRight {...page} /> }
    case 'camp':
    case 'end':
      // The run end opens Camp until the run has ended (`resolve`).
      return { left: <CampLeft {...page} />, right: <CampRight {...page} /> }
    case 'crew':
      return {
        left: <CrewLeft {...page} id={route.id} />,
        right: <CrewRight {...page} id={route.id} />,
      }
    case 'step': {
      const episode = liveEpisode(data, actions)
      return {
        left: <StepLeft episode={episode} named={named} folio={page.folio} n={route.n} />,
        right: <StepRight episode={episode} named={named} folio={page.folio} n={route.n} />,
      }
    }
    case 'told': {
      const episode = liveEpisode(data, actions)
      return {
        left: <ToldLeft episode={episode} named={named} folio={page.folio} />,
        right: <ToldRight episode={episode} named={named} folio={page.folio} />,
      }
    }
  }
}
