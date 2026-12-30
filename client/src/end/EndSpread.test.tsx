// @vitest-environment jsdom
import { act, cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { heard, lost } from '../api/awake'
import type { BookActions, EndedBook } from '../book/bookData'
import { emptyLoadout } from '../challenge/loadout'
import { initialPlayback } from '../episode/playback'
import { noAnswer } from '../testing/server'
import { endedRun, member } from '../testing/fixtures'
import { catalogue, words } from '../world/world'
import { EndLeft } from './EndSpread'
import { keepStory } from './keepStory'

vi.mock('./keepStory', () => ({ keepStory: vi.fn() }))

const keeping = vi.mocked(keepStory)

/** The savings begun, in order, each ended by the test. */
let begun: { run: string; arrive: () => void; fail: () => void }[]

beforeEach(() => {
  vi.useFakeTimers()
  vi.stubGlobal('fetch', vi.fn<typeof fetch>((_, init) => noAnswer(init)))
  heard()
  begun = []
  keeping.mockImplementation(
    (run) =>
      new Promise((resolve, reject) => {
        begun.push({ run: run.id, arrive: resolve, fail: () => reject(new Error('lost')) })
      }),
  )
})

afterEach(() => {
  cleanup()
  // ends the waking a test began
  heard()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

const actions: BookActions = {
  rest: vi.fn(),
  exchange: vi.fn(),
  setOut: vi.fn(),
  changeLoadout: vi.fn(),
  goOn: vi.fn(),
  begin: vi.fn(),
  beginAgain: vi.fn(),
  beginAnew: vi.fn(),
}

/** The left page of the ended run `id`. Where a keeping stands outlives a page, so each test has runs of its own. */
function drawn(id: string) {
  const run = endedRun([member(catalogue.crew[0]!.id)], { id })
  const data: EndedBook = { catalogue, run, playback: initialPlayback, form: emptyLoadout, busy: false, problems: [] }
  const { container, unmount } = render(<EndLeft data={data} actions={actions} />)
  const ticket = () => container.querySelector('.foot .back')!
  return {
    unmount,
    press: () => fireEvent.click(ticket()),
    waits: () => ticket().getAttribute('aria-disabled') === 'true',
    said: () => container.querySelector('[role="status"]')!.textContent,
    slip: () => container.querySelector('[role="alert"]')?.textContent ?? null,
  }
}

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))
const end = (one: () => void) => act(async () => one())

describe('keeping the story', () => {
  it('holds the ticket until the file is there, and then says so for eight seconds', async () => {
    const page = drawn('kept')
    expect([page.waits(), page.said(), page.slip()]).toEqual([false, '', null])
    page.press()
    expect([page.waits(), page.said(), page.slip()]).toEqual([true, '', null])
    await end(begun[0]!.arrive)
    expect([page.waits(), page.said(), page.slip()]).toEqual([false, words.kept, null])
    await pass(7999)
    expect(page.said()).toBe(words.kept)
    await pass(1)
    expect(page.said()).toBe('')
  })

  it('says that nothing was saved until the next press', async () => {
    const page = drawn('failed')
    page.press()
    await end(begun[0]!.fail)
    expect([page.waits(), page.said(), page.slip()]).toEqual([false, '', words.keep_failed])
    await pass(60_000)
    expect(page.slip()).toBe(words.keep_failed)
    page.press()
    expect([page.waits(), page.slip()]).toEqual([true, null])
    expect(begun).toHaveLength(2)
  })

  it('starts no second one beside the first, not even from a page drawn again', async () => {
    const page = drawn('twice')
    page.press()
    page.press()
    page.unmount()
    const again = drawn('twice')
    expect(again.waits()).toBe(true)
    again.press()
    expect(begun).toHaveLength(1)
    await end(begun[0]!.arrive)
    expect(again.said()).toBe(words.kept)
  })

  it('says that the server is slow only while it keeps', async () => {
    const page = drawn('slow')
    lost()
    await pass(1000)
    expect(page.slip()).toBeNull()
    page.press()
    expect(page.slip()).toBe(words.slow_to_wake)
    await end(begun[0]!.arrive)
    expect(page.slip()).toBeNull()
  })

  it('is not cut short by the eight seconds of the one before', async () => {
    const page = drawn('again')
    page.press()
    await end(begun[0]!.arrive)
    await pass(5000)
    page.press()
    await pass(4000)
    expect(page.waits()).toBe(true)
    await end(begun[1]!.arrive)
    await pass(7999)
    expect(page.said()).toBe(words.kept)
  })

  it('says so for its own eight seconds where the one before ended just now', async () => {
    const page = drawn('at-once')
    page.press()
    await end(begun[0]!.arrive)
    await pass(5000)
    page.press()
    await end(begun[1]!.arrive)
    await pass(7999)
    expect(page.said()).toBe(words.kept)
  })
})

describe('keeping the story of another run meanwhile', () => {
  it.each([
    ['arrives', 'arrive'],
    ['fails', 'fail'],
  ] as const)('is not touched when the first %s', async (_, how) => {
    const first = drawn(`first-${how}`)
    first.press()
    first.unmount()
    const second = drawn(`second-${how}`)
    expect(second.waits()).toBe(false)
    second.press()
    await end(begun[0]![how])
    expect([second.waits(), second.said(), second.slip()]).toEqual([true, '', null])
    await end(begun[1]!.arrive)
    expect(second.said()).toBe(words.kept)
    expect(begun.map(({ run }) => run)).toEqual([`first-${how}`, `second-${how}`])
  })
})
