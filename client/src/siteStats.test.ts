// The module copied for counting visits: what it sends is what the privacy page says.

import { expect, it, vi } from 'vitest'

import { createSiteStats } from './siteStats'

const CONFIG = { code: 'public-code', hostname: 'example.org' }

interface Visitor {
  referrer?: string
  doNotTrack?: string | null
  webdriver?: boolean
  blocked?: boolean
}

function visiting(href: string, { referrer = '', doNotTrack = null, webdriver = false, blocked = false }: Visitor = {}) {
  const sent: { url: URL; init: RequestInit }[] = []
  const page = {
    location: new URL(href),
    document: { referrer, title: 'A title' },
    navigator: { doNotTrack, webdriver },
    history: {
      pushState(_state: unknown, _unused: string, url: string) {
        page.location = new URL(url, page.location.href)
      },
    },
    addEventListener: vi.fn(),
    fetch(url: string, init: RequestInit) {
      sent.push({ url: new URL(url), init })
      return blocked ? Promise.reject(new Error('blocked')) : Promise.resolve({})
    },
  }
  const win = page as unknown as Window & typeof globalThis
  return { win, sent, pages: () => sent.map(({ url }) => url.searchParams.get('url')) }
}

it('sends the page without what follows a # and with campaign parameters only, and no title or screen size', () => {
  const { win, sent, pages } = visiting('https://example.org/play/?run=abc&utm_source=news&ref=hn#crew-halima')
  createSiteStats(CONFIG, win).start()
  expect(pages()).toEqual(['https://example.org/play/?utm_source=news&ref=hn'])
  const { url, init } = sent[0]!
  expect(url.origin + url.pathname).toBe('https://api.pirsch.io/hit')
  expect(['t', 'w', 'h'].map((name) => url.searchParams.get(name))).toEqual(['', '', ''])
  expect(init.credentials).toBe('omit')
})

it('names the site a visitor came from without its query, and never a page of ours', () => {
  const from = (referrer: string) => {
    const { win, sent } = visiting('https://example.org/', { referrer })
    createSiteStats(CONFIG, win).start()
    return sent[0]!.url.searchParams.get('ref')
  }
  expect(from('https://other.example/post?user=7#x')).toBe('https://other.example/post')
  expect(from('https://example.org/play/')).toBe('')
})

it.each<[string, string, Visitor]>([
  ['a browser that asks not to be tracked', 'https://example.org/', { doNotTrack: '1' }],
  ['an automated browser', 'https://example.org/', { webdriver: true }],
  ['another host', 'http://localhost:5174/', {}],
])('sends nothing for %s', (_, href, visitor) => {
  const { win, sent } = visiting(href, visitor)
  const stats = createSiteStats(CONFIG, win)
  stats.start()
  stats.event('Run started')
  win.history.pushState(null, '', '/next')
  expect(sent).toEqual([])
})

it('counts a page once however its # changes', () => {
  const { win, pages } = visiting('https://example.org/play/')
  const stats = createSiteStats(CONFIG, win)
  stats.start()
  stats.start()
  win.history.pushState(null, '', '/play/#crew')
  expect(pages()).toHaveLength(1)
})

it('sends an action with its details and nothing else of the page', () => {
  const { win, sent } = visiting('https://example.org/play/#step-2')
  createSiteStats(CONFIG, win).event('Run started', { game: 'salt_caravan' })
  expect(sent[0]!.url.href).toBe('https://api.pirsch.io/event')
  expect(JSON.parse(String(sent[0]!.init.body))).toMatchObject({
    identification_code: 'public-code',
    url: 'https://example.org/play/',
    title: '',
    event_name: 'Run started',
    event_meta: { game: 'salt_caravan' },
  })
})

it('leaves the page alone where the request is blocked', async () => {
  const { win, sent } = visiting('https://example.org/', { blocked: true })
  createSiteStats(CONFIG, win).start()
  // A rejection nobody handled would fail the run.
  await new Promise((resolve) => setTimeout(resolve))
  expect(sent).toHaveLength(1)
})
