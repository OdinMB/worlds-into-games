// @vitest-environment jsdom
// What the hook holds by itself; what a player sees of it is in EndSpread.test.tsx.
import { act, renderHook } from '@testing-library/react'
import { expect, it, vi } from 'vitest'

import { countAction } from '../analytics'
import { endedRun } from '../testing/fixtures'
import { keepStory } from './keepStory'
import { useKeepStory } from './useKeepStory'

vi.mock('./keepStory', () => ({ keepStory: vi.fn(() => new Promise(() => {})) }))
vi.mock('../analytics', () => ({ countAction: vi.fn() }))

it('counts a story as saved once it is, and not one that could not be', async () => {
  const { result } = renderHook(() => useKeepStory({ ...endedRun([]), id: 'e'.repeat(32) }))
  vi.mocked(keepStory).mockRejectedValueOnce(new Error('no picture'))
  await act(async () => result.current.keep())
  expect(result.current.state).toBe('failed')
  expect(countAction).not.toHaveBeenCalled()
  vi.mocked(keepStory).mockResolvedValueOnce()
  await act(async () => result.current.keep())
  expect(vi.mocked(countAction).mock.calls).toEqual([['Story saved', { game: 'salt_caravan' }]])
  vi.mocked(keepStory).mockClear()
})

it('begins one keeping where it is asked twice before the page is drawn again', () => {
  const { result } = renderHook(() => useKeepStory(endedRun([])))
  act(() => {
    result.current.keep()
    result.current.keep()
  })
  expect(result.current.state).toBe('keeping')
  expect(keepStory).toHaveBeenCalledTimes(1)
})
