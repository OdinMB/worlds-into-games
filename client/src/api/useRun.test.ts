// @vitest-environment jsdom
import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { member, runView } from '../testing/fixtures'
import * as client from './client'
import type { Catalogue, RunView } from './types'
import { useRun } from './useRun'

vi.mock('./client', async (original) => {
  const real = await original<typeof import('./client')>()
  return {
    ...real,
    getCatalogue: vi.fn(),
    currentRun: vi.fn(),
    exchangeItem: vi.fn(),
    followTelling: vi.fn(() => () => {}),
  }
})

const catalogue: Catalogue = { crew: [], items: [], stances: [], rites: [], customs: [] }
const before = runView([member('halima', 'palm-rope')])
const after = runView([member('halima', null)], { spares: ['palm-rope'] })

beforeEach(() => {
  vi.mocked(client.getCatalogue).mockResolvedValue(catalogue)
  vi.mocked(client.currentRun).mockResolvedValue(before)
})

afterEach(() => {
  vi.clearAllMocks()
})

async function loaded() {
  const hook = renderHook(() => useRun())
  await waitFor(() => expect(hook.result.current.data?.run).toEqual(before))
  return hook
}

describe('useRun’s actions', () => {
  it('are busy while the server has one, then show the run it answers with', async () => {
    const { result } = await loaded()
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

  it('keep the run and show the server’s words when it refuses, until the next action', async () => {
    const { result } = await loaded()
    vi.mocked(client.exchangeItem).mockRejectedValueOnce(new client.Refused(['nothing to put down']))
    await act(async () => {
      expect(await result.current.actions.exchange('halima', null)).toBe(false)
    })
    expect(result.current.data?.busy).toBe(false)
    expect(result.current.data?.run).toEqual(before)
    expect(result.current.data?.problems).toEqual(['nothing to put down'])
    vi.mocked(client.exchangeItem).mockResolvedValueOnce(after)
    await act(async () => {
      await result.current.actions.exchange('halima', null)
    })
    expect(result.current.data?.problems).toEqual([])
  })
})
