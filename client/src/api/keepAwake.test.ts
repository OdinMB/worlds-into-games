// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { jsonAnswer } from '../testing/server'
import { heard } from './awake'
import { keepAwake } from './keepAwake'

const MINUTE = 60_000

const fetched = vi.fn<typeof fetch>(async () => jsonAnswer({ status: 'ok' }))
let stop: () => void = () => {}

beforeEach(() => {
  vi.useFakeTimers()
  fetched.mockClear()
  vi.stubGlobal('fetch', fetched)
  show('visible')
  heard()
})

afterEach(() => {
  stop()
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

function show(state: DocumentVisibilityState): void {
  vi.spyOn(document, 'visibilityState', 'get').mockReturnValue(state)
  document.dispatchEvent(new Event('visibilitychange'))
}

const pass = (ms: number) => vi.advanceTimersByTimeAsync(ms)

describe('an open run', () => {
  it('asks the server for a sign of life once its last answer is over 10 minutes old', async () => {
    stop = keepAwake()
    await pass(10 * MINUTE)
    expect(fetched).not.toHaveBeenCalled()
    await pass(MINUTE)
    expect(fetched).toHaveBeenCalledTimes(1)
    await pass(11 * MINUTE)
    expect(fetched).toHaveBeenCalledTimes(2)
  })

  it('lets the server sleep behind a hidden page, and asks as soon as the page is back', async () => {
    stop = keepAwake()
    show('hidden')
    await pass(20 * MINUTE)
    expect(fetched).not.toHaveBeenCalled()
    show('visible')
    expect(fetched).toHaveBeenCalledTimes(1)
  })

  it.each(['pointerdown', 'keydown'])(
    'lets the server sleep after 30 minutes untouched, and asks at the next %s',
    async (touch) => {
      stop = keepAwake()
      await pass(30 * MINUTE)
      const asked = fetched.mock.calls.length
      await pass(60 * MINUTE)
      expect(fetched).toHaveBeenCalledTimes(asked)
      window.dispatchEvent(new Event(touch))
      expect(fetched).toHaveBeenCalledTimes(asked + 1)
    },
  )

  it('goes on past the 30 minutes while the page is touched', async () => {
    stop = keepAwake()
    await pass(25 * MINUTE)
    window.dispatchEvent(new Event('keydown'))
    const asked = fetched.mock.calls.length
    await pass(20 * MINUTE)
    expect(fetched.mock.calls.length).toBeGreaterThan(asked)
  })

  it('asks nothing more once it is over', async () => {
    keepAwake()()
    await pass(20 * MINUTE)
    window.dispatchEvent(new Event('pointerdown'))
    show('visible')
    expect(fetched).not.toHaveBeenCalled()
  })
})
