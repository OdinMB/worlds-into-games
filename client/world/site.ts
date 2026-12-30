// Which build is asked for (ADR-0065). A build holds one game: the first of the owner's site, with the
// overview and the legal pages; a further one of the site, in a folder of its own; or any world's game
// alone, which carries nothing of the site's.

import games from '../../worlds/site.json' with { type: 'json' }

/** A game of the site: its world's folder in worlds/, and the address it is played at. */
export interface Game {
  world: string
  path: string
}

/** The site's games (worlds/site.json, which the server reads too). The first is at `/play/`. */
export const GAMES: readonly Game[] = games

const SITE_NAME = 'Worlds into Games'

/** The site's public host, which its pages and its games name: a domain of its own, once it has one,
 * changes it here and nowhere else. */
export const PUBLIC_HOST = 'worlds-into-games.onrender.com'

/** Where the page of a game stands in client/, and so where it is played unless it has its own folder. */
const PLAY = '/play/'

export interface Build {
  world: string
  /** The address everything this build writes is under. */
  base: string
  /** The address the game is played at. */
  page: string
  /** The site the game belongs to, whose legal pages it links and whose visits it counts; null for a
   * game alone. */
  site: { name: string; host: string } | null
  /** Whether the overview and the legal pages are in this build. */
  withPages: boolean
}

/** The build the environment asks for: `SETTING` names a world to build alone, `SITE_GAME` one further
 * entry of `GAMES` as JSON (client/build.mjs sets it); neither, the site with its first game. */
export function buildFor(env: { SETTING?: string; SITE_GAME?: string }): Build {
  if (env.SETTING) return { world: env.SETTING, base: '/', page: PLAY, site: null, withPages: false }
  const site = { name: SITE_NAME, host: PUBLIC_HOST }
  if (env.SITE_GAME) {
    const { world, path } = JSON.parse(env.SITE_GAME) as Game
    return { world, base: path, page: path, site, withPages: false }
  }
  return { world: GAMES[0]!.world, base: '/', page: PLAY, site, withPages: true }
}
