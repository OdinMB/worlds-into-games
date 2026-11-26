// The one switch from an open route to its spread's two pages.

import type { BookActions, BookData } from '../api/useRun'
import { CampLeft, CampRight } from '../camp/CampSpread'
import { ChallengeLeft, ChallengeRight } from '../challenge/ChallengeSpread'
import { CrewLeft, CrewRight } from '../crew/CrewSpread'
import { StepLeft, StepRight, ToldLeft, ToldRight, type Episode } from '../episode/EpisodeSpreads'
import { HistoryLeft, HistoryRight } from '../history/HistorySpread'
import { names } from './names'
import type { SpreadPages } from './PageTurn'
import { folio, type Route } from './route'

export function spreadPages(route: Route, data: BookData, actions: BookActions): SpreadPages {
  const page = { data, actions, folio: folio(route, data.run) }
  const episode: Episode = { challenge: data.run.next.challenge, playback: data.playback }
  const named = names(data.catalogue)
  switch (route.kind) {
    case 'challenge':
      return { left: <ChallengeLeft {...page} />, right: <ChallengeRight {...page} /> }
    case 'camp':
      return { left: <CampLeft {...page} />, right: <CampRight {...page} /> }
    case 'crew':
      return {
        left: <CrewLeft {...page} id={route.id} />,
        right: <CrewRight {...page} id={route.id} />,
      }
    case 'history':
      return {
        left: <HistoryLeft {...page} page={route.page} />,
        right: <HistoryRight {...page} page={route.page} />,
      }
    case 'step':
      return {
        left: <StepLeft episode={episode} named={named} folio={page.folio} n={route.n} />,
        right: (
          <StepRight
            episode={episode}
            named={named}
            folio={page.folio}
            n={route.n}
            goOn={actions.goOn}
          />
        ),
      }
    case 'told':
      return {
        left: <ToldLeft episode={episode} named={named} folio={page.folio} />,
        right: <ToldRight episode={episode} named={named} folio={page.folio} goOn={actions.goOn} />,
      }
  }
}
