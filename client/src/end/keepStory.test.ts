// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { faces } from '@look'
import { getPast } from '../api/client'
import type { PastView } from '../api/types'
import { endedRun, entry, member, pastStep, pastView } from '../testing/fixtures'
import { fileOf } from '../world/pictures'
import { book, catalogue } from '../world/world'
import { fileData, pictureData } from './embed'
import { fileName, keepStory } from './keepStory'
import { KEPT_COLOURS } from './keptPage'

vi.mock('../api/client', async (original) => ({
  ...(await original<typeof import('../api/client')>()),
  getPast: vi.fn(),
}))
vi.mock('./embed', () => ({ fileData: vi.fn(), pictureData: vi.fn() }))

const asked = vi.mocked(getPast)
const drawn = vi.mocked(pictureData)
const fetched = vi.mocked(fileData)

/** Two members the world has a figure for, and one it has not; a threshold with a plate, and one without. */
const [ann, ben] = catalogue.crew.map(({ id }) => id) as [string, string]
const plated = { ...entry(0), challenge: 'seven-ropes' }
const RUN = endedRun([member(ann), member('newcomer'), member(ben)], {
  id: 'the-id-of-this-run',
  history: [plated, entry(1)],
})
const PASTS = ['first', 'second'].map((which) =>
  pastView(pastStep(0, `Step of the ${which}`, [{ actor: ann, line: `Beat of the ${which}.` }]), { epilogue: `End of the ${which}.` }),
) as [PastView, PastView]

const plate = fileOf({ kind: 'challenge', id: 'seven-ropes' })!
const figures = [ann, ben].map((id) => fileOf({ kind: 'crew', id })!) as [string, string]

const PAGE = '/play/?from=a-friend#/end'

/** Each file the browser was handed, by its name and what it holds. */
let saved: { name: string; from: string }[]
let blobs: Blob[]
const released = vi.fn()

beforeEach(() => {
  vi.useFakeTimers()
  saved = []
  blobs = []
  asked.mockImplementation(async (_, index) => PASTS[index]!)
  drawn.mockImplementation(async (url) => `data:image/jpeg;of,${url}`)
  fetched.mockImplementation(async (url) => `data:font/woff2;of,${url}`)
  Object.assign(URL, {
    createObjectURL: (blob: Blob) => `blob:${blobs.push(blob)}`,
    revokeObjectURL: released,
  })
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
    saved.push({ name: this.download, from: this.href })
  })
  for (const colour of KEPT_COLOURS) document.documentElement.style.setProperty(`--color-${colour}`, ` the-${colour} `)
  window.history.replaceState(null, '', PAGE)
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.clearAllMocks()
})

const textOf = (blob: Blob): Promise<string> =>
  new Promise((resolve) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.readAsText(blob)
  })

/** The one page saved, as its text. */
async function kept(): Promise<string> {
  expect(blobs).toHaveLength(1)
  vi.useRealTimers()
  return textOf(blobs[0]!)
}

const parsed = (page: string): Document => new DOMParser().parseFromString(page, 'text/html')

describe('a run kept', () => {
  it('is saved once, as a page under the game’s name, with every crossing in it', async () => {
    await keepStory(RUN)
    expect(saved).toEqual([{ name: fileName(book.title), from: 'blob:1' }])
    expect(asked.mock.calls).toEqual([
      [RUN.id, 0],
      [RUN.id, 1],
    ])
    expect(blobs[0]!.type).toMatch(/^text\/html/)
    const thresholds = [...parsed(await kept()).querySelectorAll('.threshold')].map((one) => one.textContent)
    expect(thresholds).toEqual([expect.stringContaining('Beat of the first.'), expect.stringContaining('Beat of the second.')])
  })

  it('asks for a crossing only once the one before has come', async () => {
    let arrive: (past: PastView) => void = () => {}
    asked.mockImplementationOnce(() => new Promise((resolve) => (arrive = resolve)))
    const keeping = keepStory(RUN)
    await vi.advanceTimersByTimeAsync(1000)
    expect(asked).toHaveBeenCalledTimes(1)
    arrive(PASTS[0])
    await keeping
    expect(asked).toHaveBeenCalledTimes(2)
  })

  it('shows each threshold and member the world has a picture of, and leaves out the rest', async () => {
    await keepStory(RUN)
    const page = parsed(await kept())
    const sources = (selector: string) =>
      [...page.querySelectorAll(selector)].map((one) => one.querySelector('img')?.getAttribute('src') ?? null)
    expect(sources('.threshold')).toEqual([`data:image/jpeg;of,${plate}`, null])
    expect(sources('.crew li')).toEqual([`data:image/jpeg;of,${figures[0]}`, null, `data:image/jpeg;of,${figures[1]}`])
  })

  it('wears the colours of the page it was saved from, its pictures on the same sand, and the look’s two faces', async () => {
    await keepStory(RUN)
    const page = await kept()
    expect(KEPT_COLOURS.filter((colour) => !page.includes(`--${colour}:the-${colour};`))).toEqual([])
    expect(drawn.mock.calls.map(([, , ground]) => ground)).toEqual(['the-sand', 'the-sand', 'the-sand'])
    expect(page).toContain(`'Kept Title'; src:url("data:font/woff2;of,${faces.title}")`)
    expect(page).toContain(`'Kept Text'; src:url("data:font/woff2;of,${faces.text}")`)
  })

  it('leads back to the game, and not to where in it the player stood', async () => {
    await keepStory(RUN)
    const page = await kept()
    expect(parsed(page).querySelector('a')?.getAttribute('href')).toBe(`${window.location.origin}/play/`)
    expect(page).not.toMatch(/from=a-friend|#\/end/)
  })

  it('lets go of the file only after the browser has had time to take it', async () => {
    await keepStory(RUN)
    await vi.advanceTimersByTimeAsync(10_000)
    expect(released).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(60_000)
    expect(released.mock.calls).toEqual([['blob:1']])
  })
})

describe('a run of which something did not arrive', () => {
  const failing = (url: string) => async (one: string) => {
    if (one === url) throw new Error(`no ${url}`)
    return `data:of,${one}`
  }

  it.each([
    ['the second crossing', () => asked.mockImplementation(async (_, index) => (index === 1 ? Promise.reject(new Error('no')) : PASTS[0]))],
    ['a threshold’s picture', () => drawn.mockImplementation(failing(plate))],
    ['a member’s picture', () => drawn.mockImplementation(failing(figures[1]))],
    ['a face', () => fetched.mockImplementation(failing(faces.text))],
  ])('is not saved at all: %s', async (_, fail) => {
    fail()
    await expect(keepStory(RUN)).rejects.toThrow('no')
    expect(blobs).toEqual([])
    expect(saved).toEqual([])
  })
})

describe('the file’s name', () => {
  it.each([
    ['The Long Weekend', 'the-long-weekend-story.html'],
    ['Élan & Co.: Año 2', 'elan-co-ano-2-story.html'],
    ['  “Wait…”  ', 'wait-story.html'],
    ['砂の道', 'story.html'],
  ])('of a game called %s is %s', (title, name) => {
    expect(fileName(title)).toBe(name)
  })
})
