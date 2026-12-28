// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { fakeTimeouts, htmlAnswer, jsonAnswer, noAnswer } from '../testing/server'

const MINUTE = 60_000

const fetched = vi.fn<typeof fetch>()
const healthy = async () => jsonAnswer({ status: 'ok' })
const asleep = async () => htmlAnswer()

beforeEach(() => {
  vi.useFakeTimers()
  fakeTimeouts()
  fetched.mockReset()
  vi.stubGlobal('fetch', fetched)
})

afterEach(() => {
  cleanup()
  vi.clearAllTimers()
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

/** A page just loaded: a copy of the module that has heard nothing yet. */
async function freshPage() {
  vi.resetModules()
  return import('./awake')
}

/** Lets `ms` pass, with whatever answers fall in it. */
const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

/** Whether a promise has resolved yet. */
function watch(promise: Promise<void>): { done: boolean } {
  const seen = { done: false }
  void promise.then(() => (seen.done = true))
  return seen
}

describe('waking the server', () => {
  it.each<[string, typeof fetch]>([
    ['an HTML page with a 200', async () => htmlAnswer()],
    ['other JSON', async () => jsonAnswer({ status: 'starting' })],
    ['a refused connection', async () => Promise.reject(new TypeError('Failed to fetch'))],
    ['silence', (_, init) => noAnswer(init)],
  ])('goes on asking after %s, until the server says it is well', async (_, answer) => {
    const awake = await freshPage()
    fetched.mockImplementationOnce(answer).mockImplementation(healthy)
    const woken = watch(awake.wake())
    await pass(1500)
    expect(woken.done).toBe(false)
    // the longest an attempt may take, and the pause after it
    await pass(12_000)
    expect(woken.done).toBe(true)
    expect(fetched).toHaveBeenCalledTimes(2)
  })

  it('asks once for many callers, less and less often, and never gives up', async () => {
    const awake = await freshPage()
    fetched.mockImplementation(asleep)
    const woken = [watch(awake.wake()), watch(awake.wake())]
    await pass(0)
    expect(fetched).toHaveBeenCalledTimes(1)
    await pass(20_000)
    expect(fetched).toHaveBeenCalledTimes(5)
    await pass(10 * MINUTE)
    expect(fetched).toHaveBeenCalledTimes(65)
    fetched.mockImplementation(healthy)
    await pass(10_000)
    expect(woken.map((one) => one.done)).toEqual([true, true])
  })

  it('asks nothing for 14 minutes after an answer, and asks again after them', async () => {
    const awake = await freshPage()
    fetched.mockImplementation(healthy)
    await awake.wake()
    await pass(10 * MINUTE)
    awake.heard()
    await pass(14 * MINUTE - 1)
    await awake.wake()
    expect(fetched).toHaveBeenCalledTimes(1)
    await pass(1)
    await awake.wake()
    expect(fetched).toHaveBeenCalledTimes(2)
  })

  it('ends for everyone waiting as soon as any request is answered', async () => {
    const awake = await freshPage()
    fetched.mockImplementation(asleep)
    const woken = watch(awake.wake())
    await pass(500)
    awake.heard()
    await pass(0)
    expect(woken.done).toBe(true)
    await pass(MINUTE)
    expect(fetched).toHaveBeenCalledTimes(1)
  })

  it('begins by itself when a request goes unanswered', async () => {
    const awake = await freshPage()
    awake.heard()
    fetched.mockImplementation(healthy)
    awake.lost()
    expect(awake.sinceHeard()).toBe(Infinity)
    await pass(0)
    expect(fetched).toHaveBeenCalledTimes(1)
    expect(awake.sinceHeard()).toBe(0)
  })
})

describe('the server as a page sees it', () => {
  it('is waking only once it has kept the page waiting a second, then ready', async () => {
    const awake = await freshPage()
    const { useServer } = await import('./useServer')
    const { result } = renderHook(() => useServer())
    fetched.mockImplementation(asleep)
    void awake.wake()
    await pass(999)
    expect(result.current).toBe('asking')
    await pass(1)
    expect(result.current).toBe('waking')
    fetched.mockImplementation(healthy)
    await pass(2000)
    expect(result.current).toBe('ready')
    await pass(MINUTE)
    expect(result.current).toBe('ready')
  })

  it('is never waking where it answers within the second', async () => {
    const awake = await freshPage()
    const { useServer } = await import('./useServer')
    const seen: string[] = []
    renderHook(() => seen.push(useServer()))
    fetched.mockImplementation(healthy)
    void awake.wake()
    await pass(5000)
    expect(seen.at(-1)).toBe('ready')
    expect(seen).not.toContain('waking')
  })
})

describe('a ping', () => {
  it('asks inside the 14 minutes too, once for several at a time, and counts as an answer', async () => {
    const awake = await freshPage()
    awake.heard()
    await pass(11 * MINUTE)
    fetched.mockImplementation(healthy)
    void awake.ping()
    void awake.ping()
    await pass(0)
    expect(fetched).toHaveBeenCalledTimes(1)
    expect(awake.sinceHeard()).toBe(0)
  })

  it('starts waking the server where it gets no good answer', async () => {
    const awake = await freshPage()
    awake.heard()
    fetched.mockImplementationOnce(asleep).mockImplementation(healthy)
    void awake.ping()
    await pass(0)
    expect(fetched).toHaveBeenCalledTimes(2)
    expect(awake.sinceHeard()).toBe(0)
  })

  it('adds no request to a server being woken already', async () => {
    const awake = await freshPage()
    fetched.mockImplementation(asleep)
    void awake.wake()
    await pass(0)
    void awake.ping()
    await pass(0)
    expect(fetched).toHaveBeenCalledTimes(1)
  })
})
