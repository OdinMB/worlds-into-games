import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { PUBLIC_HOST } from '../world/site'

beforeEach(() => {
  vi.resetModules()
})

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

/** What a page at `href` sends for a visit and an action, in a build with the site around it or a game alone. */
async function sentFrom(href: string, withSite: 'yes' | ''): Promise<string[]> {
  const fetch = vi.fn<(url: string) => Promise<void>>(() => Promise.resolve())
  vi.stubEnv('WITH_SITE', withSite)
  vi.stubGlobal('window', {
    location: new URL(href),
    document: { referrer: '' },
    navigator: { doNotTrack: null, webdriver: false },
    history: { pushState() {} },
    addEventListener() {},
    fetch,
  })
  const { countAction, countVisit } = await import('./analytics')
  countVisit()
  countAction('Run started', { game: 'salt_caravan' })
  return fetch.mock.calls.map(([url]) => new URL(url).pathname)
}

describe('counting visits and actions', () => {
  it('happens on the real site', async () => {
    expect(await sentFrom(`https://${PUBLIC_HOST}/play/`, 'yes')).toEqual(['/hit', '/event'])
  })

  it.each(['http://localhost:5174/play/', 'http://127.0.0.1:4199/play/', 'https://salt.example/play/'])(
    'never happens anywhere else: %s',
    async (href) => {
      expect(await sentFrom(href, 'yes')).toEqual([])
    },
  )

  it('never happens in a game alone, wherever it is', async () => {
    expect(await sentFrom(`https://${PUBLIC_HOST}/play/`, '')).toEqual([])
  })
})
