// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { StrictMode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { countAction } from '../analytics'
import { emptyLoadout, type LoadoutForm } from '../challenge/loadout'
import { entry, member, runView } from '../testing/fixtures'
import { htmlAnswer, jsonAnswer } from '../testing/server'
import { memoryStorage } from '../testing/storage'
import { words } from '../world/world'
import { heard, lost } from './awake'
import * as client from './client'
import { keepAwake } from './keepAwake'
import { keepRun, ownRun } from './ownRun'
import type { RunView, SetOutRequest } from './types'
import { useRun } from './useRun'

vi.mock('./client', async (original) => ({
  ...(await original<typeof import('./client')>()),
  readRun: vi.fn(),
  startRun: vi.fn(),
  exchangeItem: vi.fn(),
  setOut: vi.fn(),
  endRun: vi.fn(),
  followTelling: vi.fn(() => () => {}),
}))
vi.mock('./keepAwake', () => ({ keepAwake: vi.fn() }))
vi.mock('../analytics', () => ({ countAction: vi.fn() }))

const before = runView([member('halima', 'palm-rope')])
const after = runView([member('halima', null)], { spares: ['palm-rope'] })
const telling = runView([member('halima', 'palm-rope')], { phase: 'telling' })
const ended = runView([member('halima')], {
  phase: 'ended',
  position: 8,
  next: null,
  end: { reason: 'arrived', at: 7 },
})
const request: SetOutRequest = { forward: [], rite: null, customs: [] }

const fetched = vi.fn<typeof fetch>()
const letSleep = vi.fn()

beforeEach(() => {
  vi.useFakeTimers()
  vi.resetAllMocks()
  vi.stubGlobal('localStorage', memoryStorage())
  vi.stubGlobal('fetch', fetched)
  fetched.mockImplementation(async () => htmlAnswer())
  vi.mocked(client.followTelling).mockReturnValue(() => {})
  vi.mocked(keepAwake).mockReturnValue(letSleep)
  heard()
})

afterEach(() => {
  cleanup()
  // ends the waking a test began
  heard()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

/** The book open on a run this browser remembers. */
async function opened(run: RunView = before) {
  keepRun(run.id)
  vi.mocked(client.readRun).mockResolvedValueOnce(run)
  const hook = renderHook(() => useRun())
  await pass(0)
  expect(hook.result.current.data?.run).toEqual(run)
  vi.mocked(client.readRun).mockClear()
  return hook
}

type Hook = Awaited<ReturnType<typeof opened>>

/** Takes an action to its end: whether it says the server took it. */
async function take(hook: Hook, action: (actions: Hook['result']['current']['actions']) => Promise<boolean>) {
  let taken: boolean | null = null
  await act(async () => {
    taken = await action(hook.result.current.actions)
  })
  return taken
}

describe('opening', () => {
  it('shows the crew pick at once where this browser has no run, asking the server nothing', async () => {
    const drawn: unknown[] = []
    renderHook(() => drawn.push(useRun().data))
    expect(drawn[0]).toMatchObject({ run: null, busy: false, problems: [] })
    await pass(60_000)
    expect(client.readRun).not.toHaveBeenCalled()
    expect(fetched).not.toHaveBeenCalled()
  })

  it('waits for the run this browser remembers, then shows it', async () => {
    keepRun(before.id)
    let answer: (run: RunView) => void = () => {}
    vi.mocked(client.readRun).mockReturnValue(new Promise((resolve) => (answer = resolve)))
    const { result } = renderHook(() => useRun(), { wrapper: StrictMode })
    expect(result.current.data).toBeNull()
    await act(async () => answer(before))
    expect(result.current.data?.run).toEqual(before)
    expect(client.readRun).toHaveBeenCalledWith(before.id)
  })

  it('forgets a run that is over, and shows the crew pick', async () => {
    keepRun(before.id)
    vi.mocked(client.readRun).mockResolvedValue(null)
    const { result } = renderHook(() => useRun())
    await pass(0)
    expect(result.current.data).toMatchObject({ run: null, problems: [] })
    expect(ownRun()).toBeNull()
  })

  it('tries a run it cannot reach three times, then says so at the crew pick and keeps its id', async () => {
    keepRun(before.id)
    vi.mocked(client.readRun).mockRejectedValue(new client.Unreachable())
    const { result } = renderHook(() => useRun())
    await pass(5999)
    expect(result.current.data).toBeNull()
    await pass(1)
    expect(client.readRun).toHaveBeenCalledTimes(3)
    expect(result.current.data?.run).toBeNull()
    expect(result.current.data?.problems).toHaveLength(1)
    expect(ownRun()).toBe(before.id)
  })

  it('does not try again a run the server says it cannot read', async () => {
    keepRun(before.id)
    vi.mocked(client.readRun).mockRejectedValue(new client.Refused(['the run cannot be read'], 500))
    const { result } = renderHook(() => useRun())
    await pass(60_000)
    expect(client.readRun).toHaveBeenCalledTimes(1)
    expect(result.current.data?.problems).toHaveLength(1)
    expect(ownRun()).toBe(before.id)
  })
})

describe('the run this browser remembers', () => {
  it('is the one begun last, its end included, until the player begins again', async () => {
    const hook = renderHook(() => useRun())
    vi.mocked(client.startRun).mockResolvedValue(before)
    expect(await take(hook, (actions) => actions.begin({ randomize: true }))).toBe(true)
    expect(ownRun()).toBe(before.id)
    hook.unmount()

    const again = await opened(ended)
    expect(ownRun()).toBe(ended.id)
    act(() => again.result.current.actions.beginAgain())
    expect(again.result.current.data?.run).toBeNull()
    expect(ownRun()).toBeNull()
  })

  it('stays the one a second tab began meanwhile, whatever this page does with its own', async () => {
    const other = 'f'.repeat(32)
    const hook = await opened()
    keepRun(other)
    vi.mocked(client.exchangeItem).mockResolvedValue(after)
    await take(hook, (actions) => actions.exchange('halima', null))
    expect(hook.result.current.data?.run).toEqual(after)
    expect(ownRun()).toBe(other)
    vi.mocked(client.exchangeItem).mockRejectedValue(new client.Refused(['the run has ended'], 409))
    vi.mocked(client.readRun).mockResolvedValue(null)
    await take(hook, (actions) => actions.exchange('halima', null))
    expect(hook.result.current.data?.run).toBeNull()
    expect(ownRun()).toBe(other)
  })

  it('keeps the server awake while it is open, and lets it sleep once it has ended', async () => {
    const hook = await opened()
    expect(keepAwake).toHaveBeenCalledTimes(1)
    vi.mocked(client.exchangeItem).mockResolvedValue(ended)
    await take(hook, (actions) => actions.exchange('halima', null))
    expect(letSleep).toHaveBeenCalledTimes(1)
    expect(keepAwake).toHaveBeenCalledTimes(1)
  })
})

describe('what is counted', () => {
  const game = 'salt_caravan'

  it('is a run once begun, and not one that could not be', async () => {
    const hook = renderHook(() => useRun())
    vi.mocked(client.startRun).mockRejectedValueOnce(new client.Unreachable())
    await take(hook, (actions) => actions.begin({ randomize: true }))
    expect(countAction).not.toHaveBeenCalled()
    vi.mocked(client.startRun).mockResolvedValue(before)
    await take(hook, (actions) => actions.begin({ randomize: true }))
    expect(vi.mocked(countAction).mock.calls).toEqual([['Run started', { game }]])
  })

  const played = ['First encounter played', { game }]
  const finished = (ending: string) => ['Run finished', { game, ending }]
  const past = (crossed: number) => Array.from({ length: crossed }, (_, index) => entry(index))

  it.each([
    { told: 'the first encounter', crossed: 0, run: { ...after, history: past(1) }, counted: [played] },
    { told: 'a first encounter that could not be told', crossed: 0, run: after, counted: [] },
    { told: 'the second', crossed: 1, run: { ...after, history: past(2) }, counted: [] },
    { told: 'a second that could not be told', crossed: 1, run: { ...after, history: past(1) }, counted: [] },
    { told: 'the last', crossed: 7, run: { ...ended, history: past(8) }, counted: [finished('arrived')] },
    {
      told: 'a first that ends the run',
      crossed: 0,
      run: { ...ended, history: past(1), end: { reason: 'too-few-walk' as const, at: 0 } },
      counted: [played, finished('too-few-walk')],
    },
  ])('is what the player has read on going on from $told, and nothing when the run is opened again', async ({ crossed, run, counted }) => {
    const hook = await opened({ ...telling, history: past(crossed) })
    const hear = vi.mocked(client.followTelling).mock.calls[0]![2]
    act(() => hear({ name: 'told', data: { run } } as never, 1))
    expect(countAction).not.toHaveBeenCalled()
    act(() => hook.result.current.actions.goOn())
    expect(hook.result.current.data?.run).toEqual(run)
    hook.unmount()
    await opened(run)
    expect(vi.mocked(countAction).mock.calls).toEqual(counted)
  })
})

describe('an action', () => {
  it('is busy while the server has it, then shows the run it answers with', async () => {
    const { result } = await opened()
    let answer: (run: RunView) => void = () => {}
    vi.mocked(client.exchangeItem).mockReturnValue(new Promise((resolve) => (answer = resolve)))
    let taken: Promise<boolean> = Promise.resolve(false)
    act(() => {
      taken = result.current.actions.exchange('halima', null)
    })
    expect(result.current.data?.busy).toBe(true)
    await act(async () => {
      answer(after)
      expect(await taken).toBe(true)
    })
    expect(client.exchangeItem).toHaveBeenCalledWith(before.id, 'halima', null)
    expect(result.current.data?.busy).toBe(false)
    expect(result.current.data?.run).toEqual(after)
    expect(result.current.data?.problems).toEqual([])
  })

  it('refused keeps the run and shows the server’s words until the next action, reading nothing again', async () => {
    const hook = await opened()
    vi.mocked(client.exchangeItem).mockRejectedValueOnce(new client.Refused(['nothing to put down'], 422))
    expect(await take(hook, (actions) => actions.exchange('halima', null))).toBe(false)
    expect(hook.result.current.data).toMatchObject({ busy: false, run: before, problems: ['nothing to put down'] })
    expect(client.readRun).not.toHaveBeenCalled()
    vi.mocked(client.exchangeItem).mockResolvedValueOnce(after)
    await take(hook, (actions) => actions.exchange('halima', null))
    expect(hook.result.current.data?.problems).toEqual([])
  })

  it('says on the slip that the game is slow to wake, only while it waits on a server asleep', async () => {
    const { result } = await opened()
    let answer: (run: RunView) => void = () => {}
    vi.mocked(client.exchangeItem).mockReturnValue(new Promise((resolve) => (answer = resolve)))
    lost()
    await pass(1000)
    expect(result.current.data?.problems).toEqual([])
    act(() => void result.current.actions.exchange('halima', null))
    expect(result.current.data?.problems).toEqual([words.slow_to_wake])
    act(() => heard())
    expect(result.current.data?.problems).toEqual([])
    await act(async () => answer(after))
  })
})

describe('a Set out whose answer was lost', () => {
  const form: LoadoutForm = { ...emptyLoadout, custom: 'no-true-names' }

  it('shows the telling where the server took it, and is sent once', async () => {
    const hook = await opened()
    vi.mocked(client.setOut).mockRejectedValue(new client.Unreachable())
    vi.mocked(client.readRun).mockResolvedValue(telling)
    expect(await take(hook, (actions) => actions.setOut(request))).toBe(true)
    expect(client.setOut).toHaveBeenCalledTimes(1)
    expect(client.setOut).toHaveBeenCalledWith(before.id, before.position, request)
    expect(hook.result.current.data).toMatchObject({ run: telling, problems: [], busy: false })
    expect(client.followTelling).toHaveBeenCalledTimes(1)
  })

  it('says so where the server did not take it, and keeps the loadout', async () => {
    const hook = await opened()
    act(() => hook.result.current.actions.changeLoadout(form))
    const error = new client.Unreachable()
    vi.mocked(client.setOut).mockRejectedValue(error)
    vi.mocked(client.readRun).mockResolvedValue(structuredClone(before))
    expect(await take(hook, (actions) => actions.setOut(request))).toBe(false)
    expect(hook.result.current.data).toMatchObject({ run: before, problems: [error.message], form })
  })

  it('says so where the run cannot be read again either', async () => {
    const hook = await opened()
    const error = new client.Unreachable()
    vi.mocked(client.setOut).mockRejectedValue(error)
    vi.mocked(client.readRun).mockRejectedValue(new client.Refused(['the run cannot be read'], 500))
    expect(await take(hook, (actions) => actions.setOut(request))).toBe(false)
    expect(hook.result.current.data).toMatchObject({ run: before, problems: [error.message] })
  })
})

describe('a Set out pressed offline', () => {
  const form: LoadoutForm = { ...emptyLoadout, custom: 'no-true-names' }

  it('is over after three minutes, is never sent by itself, and can be pressed again', async () => {
    const hook = await opened()
    const real = await vi.importActual<typeof import('./client')>('./client')
    vi.mocked(client.setOut).mockImplementation(real.setOut)
    vi.mocked(client.readRun).mockImplementation(real.readRun)
    const asked: string[] = []
    fetched.mockImplementation(async (url) => {
      asked.push(String(url))
      throw new TypeError('Failed to fetch')
    })
    act(() => hook.result.current.actions.changeLoadout(form))
    lost()
    let taken: Promise<boolean> = Promise.resolve(true)
    act(() => {
      taken = hook.result.current.actions.setOut(request)
    })
    await pass(3 * 60_000 - 1)
    expect(hook.result.current.data).toMatchObject({ busy: true, problems: [words.slow_to_wake] })
    await pass(1)
    expect(hook.result.current.data).toMatchObject({ busy: false, run: before, form })
    expect(await taken).toBe(false)
    expect(hook.result.current.data?.problems).toEqual([new client.Unreachable().message])

    fetched.mockImplementation(async (url) => {
      asked.push(String(url))
      return jsonAnswer(url === '/api/health' ? { status: 'ok' } : telling)
    })
    await pass(60 * 60_000)
    expect(new Set(asked)).toEqual(new Set(['/api/health']))
    expect(await take(hook, (actions) => actions.setOut(request))).toBe(true)
    expect(asked.filter((url) => url.includes('/set-out'))).toHaveLength(1)
    expect(hook.result.current.data?.run).toEqual(telling)
  })
})

describe('an action sent whose answer was lost for a long while', () => {
  it('is settled by the run read again once the server is back, however late', async () => {
    const hook = await opened()
    const real = await vi.importActual<typeof import('./client')>('./client')
    vi.mocked(client.exchangeItem).mockImplementation(real.exchangeItem)
    vi.mocked(client.readRun).mockImplementation(real.readRun)
    act(() => void hook.result.current.actions.exchange('halima', null))
    await pass(10 * 60_000)
    expect(hook.result.current.data).toMatchObject({ busy: true, run: before })
    fetched.mockImplementation(async (url) => jsonAnswer(url === '/api/health' ? { status: 'ok' } : after))
    await pass(10_000)
    expect(hook.result.current.data).toMatchObject({ busy: false, run: after, problems: [] })
    expect(fetched.mock.calls.filter(([url]) => String(url).includes('/exchange'))).toHaveLength(1)
  })
})

describe('an action on a run the server no longer has', () => {
  it('gives way to the crew pick', async () => {
    const hook = await opened()
    vi.mocked(client.exchangeItem).mockRejectedValue(new client.Refused(['no such run'], 404))
    vi.mocked(client.readRun).mockResolvedValue(null)
    expect(await take(hook, (actions) => actions.exchange('halima', null))).toBe(false)
    expect(hook.result.current.data).toMatchObject({ run: null, problems: ['no such run'] })
    expect(ownRun()).toBeNull()
  })
})

describe('an action refused with a 409', () => {
  it('shows the run as it now stands with the server’s words over it', async () => {
    const hook = await opened()
    vi.mocked(client.exchangeItem).mockRejectedValue(new client.Refused(['the threshold is being told'], 409))
    vi.mocked(client.readRun).mockResolvedValue(telling)
    expect(await take(hook, (actions) => actions.exchange('halima', null))).toBe(false)
    expect(hook.result.current.data).toMatchObject({ run: telling, problems: ['the threshold is being told'] })
  })

  it('gives way to the crew pick where the run is over', async () => {
    const hook = await opened()
    vi.mocked(client.exchangeItem).mockRejectedValue(new client.Refused(['the run has ended'], 409))
    vi.mocked(client.readRun).mockResolvedValue(null)
    expect(await take(hook, (actions) => actions.exchange('halima', null))).toBe(false)
    expect(hook.result.current.data).toMatchObject({ run: null, problems: ['the run has ended'] })
    expect(ownRun()).toBeNull()
  })
})

describe('beginning a new run', () => {
  it('forgets the run left, also where only the answer to leaving it was lost', async () => {
    const hook = await opened()
    vi.mocked(client.endRun).mockRejectedValue(new client.Unreachable())
    vi.mocked(client.readRun).mockResolvedValue(null)
    expect(await take(hook, (actions) => actions.beginAnew())).toBe(true)
    expect(hook.result.current.data).toMatchObject({ run: null, problems: [] })
    expect(ownRun()).toBeNull()
  })

  it('shows the words of a server with no room for it, and reads nothing again', async () => {
    const hook = renderHook(() => useRun())
    const words = 'Too many caravans are on the road. Try again another day.'
    vi.mocked(client.startRun).mockRejectedValue(new client.Refused([words], 503))
    expect(await take(hook, (actions) => actions.begin({ randomize: true }))).toBe(false)
    expect(hook.result.current.data).toMatchObject({ run: null, busy: false, problems: [words] })
    expect(client.readRun).not.toHaveBeenCalled()
    expect(ownRun()).toBeNull()
  })
})
