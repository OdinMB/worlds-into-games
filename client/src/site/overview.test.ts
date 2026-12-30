// @vitest-environment jsdom
// The overview's ways into the games: every game of the site and no other, and back to a run only in the
// game that has one.

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import overview from '../../index.html?raw'
import { GAMES } from '../../world/site'
import { keepRun } from '../api/ownRun'
import { memoryStorage } from '../testing/storage'

vi.mock('../analytics', () => ({ countVisit: vi.fn() }))
vi.mock('../api/awake', () => ({ wake: vi.fn(() => Promise.resolve()) }))

const page = new DOMParser().parseFromString(overview, 'text/html')

function buttons(root: ParentNode): HTMLAnchorElement[] {
  return [...root.querySelectorAll<HTMLAnchorElement>('[data-play]')]
}

describe('the overview', () => {
  it.each(['.hero', '.games', '.end'])('leads to exactly the games of the site, in %s', (place) => {
    const linked = buttons(page.querySelector(place)!).map((button) => ({ world: button.dataset.play, path: button.getAttribute('href') }))
    expect(linked).toEqual(GAMES)
  })

  it('has no way into a game without a button that knows its run', () => {
    const paths = GAMES.map(({ path }) => path)
    const links = [...page.querySelectorAll('a')].filter((link) => paths.includes(link.getAttribute('href') ?? ''))
    expect(links).toEqual(buttons(page))
    for (const link of buttons(page)) expect(link.dataset.back).toBeTruthy()
  })
})

describe('a button into a game', () => {
  beforeEach(async () => {
    vi.resetModules()
    vi.stubGlobal('localStorage', memoryStorage())
    document.body.innerHTML = page.body.innerHTML
    await import('./overview')
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  const shown = () => {
    window.dispatchEvent(new Event('pageshow'))
    return new Set(buttons(document).map((button) => button.textContent))
  }

  it('says what the page says where this browser has no run', () => {
    expect(shown()).toEqual(new Set(buttons(page).map((button) => button.textContent)))
  })

  it.each(GAMES)('leads back only in the game with a run: $world', ({ world }) => {
    keepRun('0123456789abcdef0123456789abcdef', world)
    shown()
    for (const [at, button] of buttons(document).entries()) {
      const written = buttons(page)[at]!
      expect(button.textContent).toBe(button.dataset.play === world ? written.dataset.back : written.textContent)
    }
  })
})
