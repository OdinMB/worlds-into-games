// @vitest-environment jsdom
// The book in a world that is not Salt Caravan: the heist, played alone (vitest.config.ts). Every page has a
// picture or a drawing wherever one belongs, and speaks in the world's own words.
import { act, cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import App from './App'
import { heard } from './api/awake'
import { keepRun } from './api/ownRun'
import type { PastView, RunView } from './api/types'
import { atRest, entry, member, restAction, runView, threshold } from './testing/fixtures'
import { jsonAnswer } from './testing/server'
import { book, catalogue, words } from './world/world'

// The words world/build.test.ts and server/tests/world_support.py look for as well.
const SALT_CARAVANS_OWN = /caravan|camel|desert|salt|oas[ie]s|\b(rite|custom)s?\b/i

const five = catalogue.crew.slice(0, 5)
const items = catalogue.items.map((item) => item.id)
const crew = five.map(({ id, starting_item }, i) =>
  member(id, i === 4 ? null : starting_item, i === 4 ? 'lost' : i === 3 ? 'wounded' : 'fresh'),
)
const known = {
  spares: items.slice(10, 12),
  rites: catalogue.rites.slice(0, 2).map((rite) => rite.id),
  customs: catalogue.customs.slice(0, 2).map((custom) => custom.id),
}
const place = { place: 'marigold', name: 'The Marigold', picture: 'place.marigold' }
const rest = {
  ...place,
  description: 'A dance hall.',
  actions: [
    restAction('trade', 1, { kind: 'trade', gains: items.slice(12, 14) }),
    restAction('recon', 0, { kind: 'recon', reveals: 'clue', ahead: 1 }),
    restAction('tend', 1, { kind: 'tend', scope: 'all' }),
    restAction('learn', 1, { kind: 'learn', teaches: [catalogue.rites[2]!.id, catalogue.customs[2]!.id] }),
  ],
  actions_left: 3,
  closed: false,
}
const next = threshold('The Vault Door')
next.challenge.id = 'vault-door'
const history = [entry(0), entry(1)]

const RUNS = {
  road: runView(crew, { ...known, position: 2, history, next }),
  rest: atRest(crew, { ...known, next, rest, rests: [{ index: 3, name: place.name }] }),
  arrived: runView(crew, { ...known, phase: 'ended', next: null, history, end: { reason: 'arrived', at: 1 } }),
  failed: runView(crew, { ...known, phase: 'ended', next: null, history, end: { reason: 'too-few-walk', at: 1 } }),
} satisfies Record<string, RunView>

/** A crossing read again: a page that shows an item close up, and one of the threshold's own. */
const beat = { turn: 0, action: 'acts', target: null, item: null, lights: [], line: 'It happens.' }
const PAST: PastView = {
  challenge: next.challenge,
  parts: [
    { name: 'step', data: { turn: 0, title: 'A Knock' } },
    { name: 'beat', data: { ...beat, actor: five[0]!.id, pictures: [`crew.${five[0]!.id}`], close_up: items[0]! } },
    { name: 'beat', data: { ...beat, actor: 'vault-door', pictures: ['mood.wet-street'], close_up: null } },
    { name: 'step-end', data: { turn: 0, consequence: null } },
  ],
  told: { epilogue: 'The door shuts.', picture: 'vignette.none', debrief: [{ member: five[1]!.id, line: 'Well.' }] },
}

let shown: RunView | null

beforeEach(() => {
  shown = null
  vi.stubGlobal('fetch', async (path: string) => {
    if (path === '/api/health') return jsonAnswer({ status: 'ok' })
    return jsonAnswer(path.includes('/history/') ? PAST : shown)
  })
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
  localStorage.clear()
  // Every beat of a step at once, since nobody is here to turn to the next.
  localStorage.setItem('salt-caravan.pace', 'all')
  heard()
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const settled = () => act(() => new Promise((resolve) => setTimeout(resolve, 60)))

async function open(run: RunView | null, hash: string): Promise<HTMLElement> {
  if (run !== null) keepRun(run.id)
  shown = run
  window.location.hash = hash
  const { container } = render(<App />)
  await settled()
  await settled()
  expect(container.textContent).not.toContain('Opening the book')
  return container
}

// The book's own drawings, which every world has: the paper's filters, the gear, the road, the small marks.
const THE_BOOKS_OWN = 'svg[width="0"], .gear, .road-svg, .sprig, .tap, .xarrows'

/** Every picture of the world's on the page is a file with an address or a drawing with something in it, and
 * there are at least `some`. */
function expectPictures(page: HTMLElement, some = 1): void {
  const pictures = [...page.querySelectorAll('img, svg')].filter((one) => one.closest(THE_BOOKS_OWN) === null)
  expect(pictures.length).toBeGreaterThanOrEqual(some)
  const empty = pictures.filter((one) =>
    one.localName === 'img' ? !one.getAttribute('src') : one.querySelector('path, circle, ellipse, rect, line, polygon, use') === null,
  )
  expect(empty.map((one) => one.outerHTML)).toEqual([])
}

/** The page's words, and those only a screen reader says. */
function said(page: HTMLElement): string {
  const labels = [...page.querySelectorAll('[alt], [aria-label], [title]')].flatMap((one) =>
    ['alt', 'aria-label', 'title'].map((name) => one.getAttribute(name) ?? ''),
  )
  return [page.textContent, ...labels].join('\n')
}

it('is the heist, alone', () => {
  expect(import.meta.env.WORLD).toBe('long_weekend')
  expect(import.meta.env.WITH_SITE).toBe('')
  expect(book.title).toBe('The Long Weekend')
})

describe('the crew pick', () => {
  it('shows the heist’s ten, before and after five are chosen', async () => {
    const page = await open(null, '')
    expectPictures(page, 10)
    for (const { name } of catalogue.crew) expect(page.textContent).toContain(name)
    for (const each of [...page.querySelectorAll('button[aria-pressed]')].slice(0, 5)) fireEvent.click(each)
    await settled()
    expect(page.querySelectorAll('button[aria-pressed="true"]')).toHaveLength(5)
    expectPictures(page, 15)
    expect(said(page)).not.toMatch(SALT_CARAVANS_OWN)
  })
})

describe('the book', () => {
  it.each([
    { run: 'road', hash: 'challenge' },
    { run: 'road', hash: `crew-${five[0]!.id}` },
    { run: 'road', hash: 'items' },
    { run: 'road', hash: 'rites' },
    { run: 'road', hash: 'settings', without: true },
    { run: 'road', hash: 'history' },
    { run: 'rest', hash: 'rest' },
    { run: 'arrived', hash: 'end' },
    { run: 'failed', hash: 'end' },
    { run: 'arrived', hash: 'past-1-step-1' },
    { run: 'arrived', hash: 'past-1-told' },
  ] as { run: keyof typeof RUNS; hash: string; without?: true }[])('has every picture and no word of Salt Caravan’s at #$hash ($run)', async ({ run, hash, without }) => {
    const page = await open(RUNS[run], `#${hash}`)
    expect(window.location.hash).toBe(`#${hash}`)
    // Settings is the one spread without a picture of the world's.
    expectPictures(page, without ? 0 : 1)
    expect(said(page)).not.toMatch(SALT_CARAVANS_OWN)
  })

  it('calls its rites and customs what the heist calls them', async () => {
    const shelf = await open(RUNS.road, '#rites')
    expect([...shelf.querySelectorAll('h2')].map((one) => one.textContent)).toEqual(['Warm-ups', 'House Rules'])
    expect(shelf.querySelector('[data-tab="rites"]')?.textContent).toBe('Warm-ups & Rules')
    cleanup()
    const slots = await open(RUNS.road, '#challenge')
    for (const text of ['Warm-up', 'Add a warm-up', 'House rule', 'Add a house rule']) {
      expect(slots.textContent).toContain(text)
    }
  })

  it('ends in the heist’s words, whichever way it ends', async () => {
    const arrived = await open(RUNS.arrived, '#end')
    expect(arrived.textContent).toContain(words.arrived)
    cleanup()
    const failed = await open(RUNS.failed, '#end')
    expect(failed.textContent).toContain(words.failed.split('{place}')[1])
  })
})
