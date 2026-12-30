// @vitest-environment jsdom
// What the hook holds by itself; what a player sees of it is in EndSpread.test.tsx.
import { act, renderHook } from '@testing-library/react'
import { expect, it, vi } from 'vitest'

import { endedRun } from '../testing/fixtures'
import { keepStory } from './keepStory'
import { useKeepStory } from './useKeepStory'

vi.mock('./keepStory', () => ({ keepStory: vi.fn(() => new Promise(() => {})) }))

it('begins one keeping where it is asked twice before the page is drawn again', () => {
  const { result } = renderHook(() => useKeepStory(endedRun([])))
  act(() => {
    result.current.keep()
    result.current.keep()
  })
  expect(result.current.state).toBe('keeping')
  expect(keepStory).toHaveBeenCalledTimes(1)
})
