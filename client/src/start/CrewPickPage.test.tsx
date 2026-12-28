// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { heard, lost } from '../api/awake'
import { catalogue } from '../api/catalogue'
import { htmlAnswer, jsonAnswer } from '../testing/server'
import { CrewPickPage } from './CrewPickPage'

const fetched = vi.fn<typeof fetch>()

beforeEach(() => {
  vi.useFakeTimers()
  vi.stubGlobal('fetch', fetched)
  fetched.mockImplementation(async () => htmlAnswer())
})

afterEach(() => {
  cleanup()
  // ends the waking a test began
  heard()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

/** The crew pick, five drawn, on a page whose server is asleep. */
function drawn() {
  lost()
  const onBegin = vi.fn()
  render(<CrewPickPage catalogue={catalogue} busy={false} problems={[]} onBegin={onBegin} />)
  fireEvent.click(screen.getByRole('button', { name: 'Draw five at random' }))
  const start = screen.getByRole('button', { name: 'Set out with these five' })
  return { onBegin, start, note: screen.getByRole('status') }
}

describe('five picked while the server is asleep', () => {
  it('cannot set out until it wakes, and then can on the same page', async () => {
    const { onBegin, start } = drawn()
    fireEvent.click(start)
    await pass(1000)
    fireEvent.click(start)
    expect(start.getAttribute('aria-disabled')).toBe('true')
    expect(onBegin).not.toHaveBeenCalled()

    fetched.mockImplementation(async () => jsonAnswer({ status: 'ok' }))
    await pass(2000)
    expect(start.getAttribute('aria-disabled')).toBeNull()
    fireEvent.click(start)
    expect(onBegin).toHaveBeenCalledTimes(1)
    expect(onBegin.mock.calls[0][0].crew).toHaveLength(5)
  })

  it('are told why once the wait is a second long, until the server wakes', async () => {
    const { note } = drawn()
    await pass(999)
    expect(note.textContent).toBe('')
    await pass(1)
    expect(note.textContent).not.toBe('')
    fetched.mockImplementation(async () => jsonAnswer({ status: 'ok' }))
    await pass(2000)
    expect(note.textContent).toBe('')
  })
})

describe('a crew sent off, the server not having answered yet', () => {
  it('cannot be changed, since the run begins with the five sent', () => {
    heard()
    const page = (busy: boolean) => (
      <CrewPickPage catalogue={catalogue} busy={busy} problems={[]} onBegin={vi.fn()} />
    )
    const { rerender } = render(page(false))
    fireEvent.click(screen.getByRole('button', { name: 'Draw five at random' }))
    const picked = () =>
      screen.getAllByRole('button', { pressed: true }).map((button) => button.getAttribute('aria-label'))
    const sent = picked()
    expect(sent).toHaveLength(5)
    rerender(page(true))
    fireEvent.click(screen.getAllByRole('button', { pressed: false })[0])
    fireEvent.click(screen.getAllByRole('button', { pressed: true })[0])
    fireEvent.click(screen.getAllByRole('button', { name: /^Take off/ })[0])
    expect(picked()).toEqual(sent)
  })
})

describe('too few picked while the server is asleep', () => {
  it('says how many are left to pick, not that the server is awaited', async () => {
    lost()
    render(<CrewPickPage catalogue={catalogue} busy={false} problems={[]} onBegin={vi.fn()} />)
    await pass(1000)
    const start = screen.getByRole('button', { name: 'Set out with these five' })
    expect(start.querySelector('.tip')?.textContent).toMatch(/^Pick/)
  })
})
