// Counts visits to the overview and to the site's games, and a few actions in them, with Pirsch
// (siteStats.ts). The privacy page (../privacy/index.html) says what is sent and names every action here:
// change them together. What follows a `#` is never sent and a change of it is no visit, so leafing through
// the book counts nothing; no address of ours holds a run's id, and no action carries it.

import { createSiteStats, type SiteStats } from './siteStats'

/** The site's identification code at Pirsch. Public: it only allows sending. */
const CODE = 'qSwZJU1Ss1l9O3jW21MUEJrFNWtccrJd'

/** What is counted beside visits, each with its details: fixed words of ours, never anything about the player
 * or which run it is. A name once used stays, or its count begins anew. */
export interface Actions {
  'Run started': { game: string }
  /** The one that says somebody plays: a crew is picked in a minute, by crawlers too. */
  'First encounter played': { game: string }
  'Run finished': { game: string; ending: 'arrived' | 'too-few-walk' | 'left' }
  'Story saved': { game: string }
  'Source code click': Record<string, never>
  'Donate click': Record<string, never>
}

let stats: SiteStats | undefined

/** Made at the first use, since a test may have no window. It counts on the site's own host only. */
function siteStats(): SiteStats {
  stats ??= createSiteStats({ code: CODE, hostname: import.meta.env.PUBLIC_HOST })
  return stats
}

/** Counts this visit, on the owner's site only. */
export function countVisit(): void {
  if (import.meta.env.WITH_SITE) siteStats().start()
}

/** Counts an action, on the owner's site only. */
export function countAction<Name extends keyof Actions>(name: Name, details: Actions[Name]): void {
  if (import.meta.env.WITH_SITE) siteStats().event(name, details)
}
