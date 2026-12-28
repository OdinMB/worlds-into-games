// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { member, runView, step } from '../testing/fixtures'
import * as client from './client'
import type { RunView, TellingEvent } from './types'
import { useTelling } from './useTelling'

vi.mock('./client', async (original) => ({
  ...(await original<typeof import('./client')>()),
  readRun: vi.fn(),
  followTelling: vi.fn(),
}))

/** One following of the telling, as the test plays the server's side of it. */
interface Following {
  runId: string
  seen: number
  send: (id: number, event: TellingEvent) => void
  close: () => void
  stopped: boolean
}

const crew = [member('halima')]
const telling = runView(crew, { phase: 'telling', position: 2 })
const before = runView(crew, { position: 2 })
const crossed = runView(crew, { position: 3 })
const told: TellingEvent = { name: 'told', data: { epilogue: 'So it went.', picture: '', debrief: [], run: crossed } }

let followings: Following[] = []
const onRun = vi.fn<(run: RunView | null) => void>()
const onUnreadable = vi.fn<() => void>()

beforeEach(() => {
  vi.useFakeTimers()
  vi.resetAllMocks()
  followings = []
  vi.mocked(client.followTelling).mockImplementation((runId, seen, onEvent, onGone) => {
    const following: Following = {
      runId,
      seen,
      send: (id, event) => act(() => onEvent(event, id)),
      close: () => act(() => onGone()),
      stopped: false,
    }
    followings.push(following)
    return () => {
      following.stopped = true
    }
  })
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

/** A telling followed as far as its first step, its event 1. */
function followed(run: RunView = telling) {
  const hook = renderHook(({ shown }) => useTelling(shown, { onRun, onUnreadable }), {
    initialProps: { shown: run },
  })
  followings[0].send(1, step(1))
  return hook
}

describe('a run on the road', () => {
  it('has no telling to follow', () => {
    const { result } = renderHook(() => useTelling(before, { onRun, onUnreadable }))
    expect(followings).toEqual([])
    expect(result.current.status).toBe('waiting')
  })
})

describe('a telling whose stream closes before its end', () => {
  it('is followed again after a second while it is still told, the page kept as it is', async () => {
    const { result } = followed()
    vi.mocked(client.readRun).mockResolvedValue(structuredClone(telling))
    followings[0].close()
    await pass(999)
    expect(followings).toHaveLength(1)
    await pass(1)
    expect(followings).toHaveLength(2)
    expect(followings[1]).toMatchObject({ runId: telling.id, seen: 1 })
    expect(result.current.steps).toHaveLength(1)
    followings[1].send(2, step(2))
    expect(result.current.steps).toHaveLength(2)
    expect(onRun).not.toHaveBeenCalled()
  })

  it('ends untold, with the run after it, where the run is back before its threshold', async () => {
    const { result } = followed()
    vi.mocked(client.readRun).mockResolvedValue(before)
    followings[0].close()
    await pass(5000)
    expect(result.current).toMatchObject({ status: 'untold', after: before })
    expect(onRun).not.toHaveBeenCalled()
    expect(followings).toHaveLength(1)
  })

  it('is followed once more where the threshold is crossed, and told where the server still holds it', async () => {
    const { result } = followed()
    vi.mocked(client.readRun).mockResolvedValue(crossed)
    followings[0].close()
    await pass(1000)
    expect(followings[1].seen).toBe(1)
    followings[1].send(2, told)
    expect(result.current).toMatchObject({ status: 'told', after: crossed })
    await pass(5000)
    expect(onRun).not.toHaveBeenCalled()
  })

  it('gives way to the run where the threshold is crossed and the story is gone', async () => {
    followed()
    vi.mocked(client.readRun).mockResolvedValue(crossed)
    followings[0].close()
    await pass(1000)
    followings[1].close()
    await pass(5000)
    expect(onRun).toHaveBeenCalledTimes(1)
    expect(onRun).toHaveBeenCalledWith(crossed)
    expect(followings).toHaveLength(2)
  })

  it('gives way to a run already telling its next threshold, whose events are another story’s', async () => {
    followed()
    const next = runView(crew, { phase: 'telling', position: 3 })
    vi.mocked(client.readRun).mockResolvedValue(next)
    followings[0].close()
    await pass(5000)
    expect(onRun).toHaveBeenCalledWith(next)
    expect(followings).toHaveLength(1)
  })

  it('gives way to no run where the run is over for this browser', async () => {
    followed()
    vi.mocked(client.readRun).mockResolvedValue(null)
    followings[0].close()
    await pass(0)
    expect(onRun).toHaveBeenCalledWith(null)
  })

  it('says so where the run cannot be read', async () => {
    followed()
    vi.mocked(client.readRun).mockRejectedValue(new client.Refused(['the run cannot be read'], 500))
    followings[0].close()
    await pass(0)
    expect(onUnreadable).toHaveBeenCalledTimes(1)
    expect(onRun).not.toHaveBeenCalled()
  })
})

describe('a telling no longer on show', () => {
  it.each<[string, () => Promise<RunView | null>]>([
    ['that it is over', async () => null],
    ['that it is still told', async () => structuredClone(telling)],
    ['that it cannot be read', async () => Promise.reject(new client.Refused(['no'], 500))],
  ])('is left alone, though the answer comes late %s', async (_, late) => {
    const { rerender } = followed()
    let answer: (run: Promise<RunView | null>) => void = () => {}
    vi.mocked(client.readRun).mockReturnValue(new Promise((resolve) => (answer = resolve)))
    followings[0].close()
    rerender({ shown: crossed })
    answer(late())
    await pass(5000)
    expect(onRun).not.toHaveBeenCalled()
    expect(onUnreadable).not.toHaveBeenCalled()
    expect(followings).toHaveLength(1)
    expect(followings[0].stopped).toBe(true)
  })

  it('is not followed again when its second’s wait is up', async () => {
    const { rerender } = followed()
    vi.mocked(client.readRun).mockResolvedValue(structuredClone(telling))
    followings[0].close()
    await pass(500)
    rerender({ shown: before })
    await pass(5000)
    expect(followings).toHaveLength(1)
  })
})

describe('a new Set out', () => {
  it('starts from an empty page and its own first event', () => {
    const { result, rerender } = followed()
    followings[0].send(2, told)
    rerender({ shown: crossed })
    rerender({ shown: runView(crew, { phase: 'telling', position: 3 }) })
    expect(result.current.steps).toEqual([])
    expect(followings[1].seen).toBe(0)
  })
})
