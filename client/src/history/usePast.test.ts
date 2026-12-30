// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import * as client from '../api/client'
import type { PastView } from '../api/types'
import { threshold } from '../testing/fixtures'
import { usePast } from './usePast'

vi.mock('../api/client', async (original) => ({
  ...(await original<typeof import('../api/client')>()),
  getPast: vi.fn(),
}))

afterEach(cleanup)

const RUN = '0'.repeat(32)
const view: PastView = {
  challenge: threshold().challenge,
  parts: [],
  told: { epilogue: 'The rope holds.', picture: '', debrief: [] },
}

describe('a crossing read again', () => {
  it('says why it could not be read, asks again the next time it is opened, and then no more', async () => {
    const asked = vi.mocked(client.getPast)
    asked.mockRejectedValueOnce(new client.Refused(['the page is missing'], 500))
    const failed = renderHook(() => usePast(RUN, 2))
    expect(failed.result.current).toEqual({ kind: 'loading' })
    await act(async () => {})
    expect(failed.result.current).toEqual({ kind: 'failed', problems: ['the page is missing'] })
    expect(asked).toHaveBeenCalledTimes(1)
    failed.unmount()

    asked.mockResolvedValueOnce(view)
    const again = renderHook(() => usePast(RUN, 2))
    expect(again.result.current).toEqual({ kind: 'loading' })
    await act(async () => {})
    expect(again.result.current).toMatchObject({ kind: 'read', view })
    // The second crossing is the run's episode 1.
    expect(asked.mock.calls).toEqual([
      [RUN, 1],
      [RUN, 1],
    ])
    again.unmount()

    expect(renderHook(() => usePast(RUN, 2)).result.current).toMatchObject({ kind: 'read', view })
    expect(asked).toHaveBeenCalledTimes(2)
  })
})
