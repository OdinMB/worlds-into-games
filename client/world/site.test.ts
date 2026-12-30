import { describe, expect, it } from 'vitest'

import { buildFor, GAMES, PUBLIC_HOST } from './site'

const SITE = { name: 'Worlds into Games', host: PUBLIC_HOST }
const HEIST = { world: 'long_weekend', path: '/long-weekend/' }

describe('the games of the site', () => {
  it('begin with the one at /play/, and each has a folder of its own', () => {
    const paths = GAMES.map((game) => game.path)
    expect(paths[0]).toBe('/play/')
    expect(new Set(paths).size).toBe(paths.length)
    // Those in brackets are taken by the first build, or by the server.
    for (const path of paths) expect(path).toMatch(/^\/(?!(api|assets|imprint|overview|privacy|world)\/)[a-z][a-z-]*\/$/)
  })
})

describe('the build asked for', () => {
  it('is the site with its first game where nothing is named', () => {
    const site = { world: GAMES[0]!.world, base: '/', page: '/play/', site: SITE, withPages: true }
    expect(buildFor({})).toEqual(site)
    expect(buildFor({ SETTING: '', SITE_GAME: '' })).toEqual(site)
  })

  it('is a further game of the site in its own folder, without the pages', () => {
    expect(buildFor({ SITE_GAME: JSON.stringify(HEIST) })).toEqual({
      world: 'long_weekend',
      base: '/long-weekend/',
      page: '/long-weekend/',
      site: SITE,
      withPages: false,
    })
  })

  it.each(['a_strangers', 'salt_caravan', 'long_weekend'])('is a game alone, with nothing of the site’s, for SETTING=%s', (world) => {
    const alone = { world, base: '/', page: '/play/', site: null, withPages: false }
    expect(buildFor({ SETTING: world })).toEqual(alone)
    expect(buildFor({ SETTING: world, SITE_GAME: JSON.stringify(HEIST) })).toEqual(alone)
  })
})
