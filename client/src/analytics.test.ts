import { afterEach, describe, expect, it, vi } from 'vitest'

import { counts, countVisit } from './analytics'

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

describe('counting a visit', () => {
  it.each(['worlds-into-games.onrender.com', 'salt.example'])('counts on the real site, %s', (host) => {
    expect(counts(true, host)).toBe(true)
  })

  it.each(['localhost', 'game.localhost', '127.0.0.1', '192.168.0.12', '[::1]', 'my-laptop'])(
    'never counts a build looked at locally, on %s',
    (host) => {
      expect(counts(true, host)).toBe(false)
    },
  )

  it('never counts in development', () => {
    expect(counts(false, 'worlds-into-games.onrender.com')).toBe(false)
  })

  it.each([
    { game: 'of the site', withSite: 'yes', scripts: 1 },
    { game: 'alone', withSite: '', scripts: 0 },
  ])('loads $scripts scripts for a game $game that is online', ({ withSite, scripts }) => {
    const append = vi.fn()
    vi.stubEnv('PROD', true)
    vi.stubEnv('WITH_SITE', withSite)
    vi.stubGlobal('location', { hostname: 'salt.example' })
    vi.stubGlobal('document', { createElement: () => ({}), head: { append } })
    countVisit()
    expect(append).toHaveBeenCalledTimes(scripts)
  })
})
