// The one switch from an open route to its spread's two pages. The run is narrowed once here: a
// run still on the road opens its Resting place (narrowed again to the visit the crew stand at),
// Challenge, crew, Items, Rites & Customs, Settings and live episode spreads, which read its threshold
// ahead; an ended one only History, its re-readings and the run end. The step pages, live and
// re-read, read the reader's snapshot of the step on show from the frame they are drawn in
// (episode/readerContext.ts), not from here.

import type { SetOutRequest } from '../api/types'
import {
  isEnded,
  type BookActions,
  type BookData,
  type EndedBook,
  type OpenBook,
} from '../api/useRun'
import { toSetOutRequest, type LoadoutForm } from '../challenge/loadout'
import { ChallengeLeft, ChallengeRight } from '../challenge/ChallengeSpread'
import { CrewLeft, CrewRight } from '../crew/CrewSpread'
import { crossingEntry } from '../episode/crossing'
import { EndLeft, EndRight } from '../end/EndSpread'
import { StepLeft, StepRight, ToldLeft, ToldRight, type Episode } from '../episode/EpisodeSpreads'
import { HistoryLeft, HistoryRight } from '../history/HistorySpread'
import { PastLeft, PastRight } from '../history/PastSpread'
import { ItemsLeft, ItemsRight } from '../items/ItemsSpread'
import { RestLeft, RestRight } from '../rest/RestSpread'
import { RitesLeft, RitesRight } from '../rites/RitesSpread'
import { SettingsLeft, SettingsRight } from '../settings/SettingsSpread'
import { names } from './names'
import type { SpreadPages } from './PageTurn'
import { toHash, type PastRoute, type Route } from './route'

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
  if (route.kind === 'past') {
    return {
      left: <PastLeft data={data} route={route} />,
      right: <PastRight data={data} route={route} />,
    }
  }
  const page = { data, actions }
  return {
    left: <HistoryLeft {...page} page={route.page} />,
    right: <HistoryRight {...page} page={route.page} />,
  }
}

function endedSpread(route: Route, data: EndedBook, actions: BookActions): SpreadPages {
  if (route.kind === 'history' || route.kind === 'past') {
    return historySpread(route, data, actions)
  }
  // Every other route opens the run end once the run has ended (`resolve`).
  const page = { data, actions }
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
    crossing: crossingEntry(data.playback),
  }
}

function openSpread(route: Route, data: OpenBook, actions: BookActions): SpreadPages {
  const page = { data, actions }
  const named = names(data.catalogue)
  const challenge = () => ({ left: <ChallengeLeft {...page} />, right: <ChallengeRight {...page} /> })
  switch (route.kind) {
    case 'history':
    case 'past':
      return historySpread(route, data, actions)
    case 'challenge':
    case 'end':
      // The run end opens the Challenge until the run has ended (`resolve`).
      return challenge()
    case 'rest': {
      // `resolve` opens the resting place only while the crew stand at one.
      const rest = data.run.rest
      if (rest === null) return challenge()
      return { left: <RestLeft {...page} rest={rest} />, right: <RestRight {...page} rest={rest} /> }
    }
    case 'crew':
      // One spread for the whole crew: the left page stays as it is from member to member, and
      // the right page is drawn anew for each, so a picker open for one closes on the next.
      return {
        left: <CrewLeft {...page} id={route.id} />,
        right: <CrewRight key={route.id} {...page} id={route.id} />,
      }
    case 'items':
      return { left: <ItemsLeft {...page} />, right: <ItemsRight {...page} /> }
    case 'rites':
      return { left: <RitesLeft {...page} />, right: <RitesRight {...page} /> }
    case 'settings':
      return { left: <SettingsLeft {...page} />, right: <SettingsRight /> }
    case 'step': {
      const episode = liveEpisode(data, actions)
      return {
        left: <StepLeft episode={episode} named={named} n={route.n} />,
        right: <StepRight episode={episode} named={named} n={route.n} />,
      }
    }
    case 'told': {
      const episode = liveEpisode(data, actions)
      return {
        left: <ToldLeft episode={episode} named={named} />,
        right: <ToldRight episode={episode} named={named} />,
      }
    }
  }
}
