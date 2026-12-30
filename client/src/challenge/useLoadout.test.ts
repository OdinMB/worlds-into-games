// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { member, runView } from '../testing/fixtures'
import { emptyLoadout, type LoadoutForm } from './loadout'
import { useLoadout } from './useLoadout'

afterEach(cleanup)

const crew = [member('halima', 'hem-needle')]
const first = runView(crew)
const form: LoadoutForm = {
  forward: [{ member: 'halima', stance: 'steady', carriesItem: true }, null, null],
  rite: null,
  custom: null,
}

/** The form set for the first threshold. */
function set() {
  const hook = renderHook(({ run }) => useLoadout(run), { initialProps: { run: first } })
  act(() => hook.result.current[1](form))
  expect(hook.result.current[0]).toEqual(form)
  return hook
}

describe('the loadout form', () => {
  it('is empty at the next threshold, and in another run at the same one', () => {
    const next = set()
    next.rerender({ run: { ...first, position: 1 } })
    expect(next.result.current[0]).toEqual(emptyLoadout)

    const other = set()
    other.rerender({ run: { ...first, id: 'f'.repeat(32) } })
    expect(other.result.current[0]).toEqual(emptyLoadout)
  })

  it('keeps what was set while the crew stand before the same threshold', () => {
    const { result, rerender } = set()
    rerender({ run: { ...first, phase: 'telling' } })
    rerender({ run: structuredClone(first) })
    expect(result.current[0]).toEqual(form)
  })
})
