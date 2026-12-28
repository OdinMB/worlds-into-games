// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { UprightNote } from './UprightNote'

interface Screen {
  width: number
  height: number
  touch: boolean
}

const PHONE = { width: 390, height: 844, touch: true }
const PHONE_SIDEWAYS = { width: 844, height: 390, touch: true }

let shown: Screen = PHONE
const listeners = new Set<() => void>()

/** Whether the screen on show meets a query's features, joined by `and`; one not known here fails
 * the test. */
function meets(query: string): boolean {
  return query.split(' and ').every((feature) => {
    if (feature === '(orientation: portrait)') return shown.height >= shown.width
    if (feature === '(pointer: coarse)') return shown.touch
    const widest = /^\(max-width: (\d+)px\)$/.exec(feature)
    if (widest === null) throw new Error(`a feature this test does not know: ${feature}`)
    return shown.width <= Number(widest[1])
  })
}

beforeEach(() => {
  vi.useFakeTimers()
  shown = PHONE
  listeners.clear()
  vi.stubGlobal('matchMedia', (query: string) => ({
    get matches() {
      return meets(query)
    },
    addEventListener: (_: string, listener: () => void) => listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) => listeners.delete(listener),
  }))
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const settle = () => act(() => vi.advanceTimersByTimeAsync(1000))

async function turnTo(next: Screen) {
  act(() => {
    shown = next
    for (const listener of listeners) listener()
  })
  await settle()
}

const dismiss = () => screen.queryByRole('button')
/** What a screen reader is told of the note. */
const heard = () => screen.getByRole('status').textContent

describe('the note on a phone held upright', () => {
  it('fills a region already there, so that it is heard where the game opens upright', async () => {
    render(<UprightNote />)
    expect(heard()).toBe('')
    await settle()
    expect(heard()).not.toBe('')
  })

  it('comes and goes with the screen, and leaves focus where it is', async () => {
    shown = PHONE_SIDEWAYS
    render(
      <>
        <UprightNote />
        <a href="#rest">Reading here</a>
      </>,
    )
    await settle()
    const reading = screen.getByText('Reading here')
    reading.focus()
    expect(heard()).toBe('')
    await turnTo(PHONE)
    expect(heard()).not.toBe('')
    expect(dismiss()).not.toBeNull()
    expect(document.activeElement).toBe(reading)
    await turnTo(PHONE_SIDEWAYS)
    expect(heard()).toBe('')
    expect(dismiss()).toBeNull()
  })

  it('stays away once dismissed, however the screen is turned after', async () => {
    render(<UprightNote />)
    await settle()
    fireEvent.click(dismiss()!)
    expect(heard()).toBe('')
    await turnTo(PHONE_SIDEWAYS)
    await turnTo(PHONE)
    expect(dismiss()).toBeNull()
  })

  it.each<[string, Screen]>([
    ['a tablet held upright, where the tabs fit', { width: 820, height: 1180, touch: true }],
    ['a narrow window on a desktop, which cannot be turned', { width: 390, height: 844, touch: false }],
    ['a desktop', { width: 1280, height: 800, touch: false }],
  ])('does not show on %s', async (_, where) => {
    shown = where
    render(<UprightNote />)
    await settle()
    expect(heard()).toBe('')
  })
})
