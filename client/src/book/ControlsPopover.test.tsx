// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { usePicker } from './usePicker'

/** A page with one chip that opens two controls. */
function Page() {
  const { toggle, picker } = usePicker()
  const controls = (
    <>
      <button type="button">First</button>
      <a href="/last">Last</a>
    </>
  )
  return (
    <>
      <button type="button" onClick={(event) => toggle(event.currentTarget, { label: 'Some controls', controls })}>
        Chip
      </button>
      <button type="button">Elsewhere</button>
      {picker}
    </>
  )
}

beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    },
  )
  render(<Page />)
  fireEvent.click(screen.getByText('Chip'))
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const open = () => screen.queryByRole('dialog', { name: 'Some controls' })

/** Presses Tab on `at`; whether the browser may move focus itself. */
function tab(at: HTMLElement, shiftKey = false): boolean {
  at.focus()
  return fireEvent.keyDown(at, { key: 'Tab', shiftKey })
}

describe('a popover of controls', () => {
  it('opens on its first control and says so on its chip', () => {
    expect(open()).not.toBeNull()
    expect(document.activeElement).toBe(screen.getByText('First'))
    expect(screen.getByText('Chip').getAttribute('aria-expanded')).toBe('true')
  })

  it('keeps by its chip as the page scrolls', () => {
    const before = open()?.style.top
    screen.getByText('Chip').getBoundingClientRect = () => new DOMRect(200, 300, 80, 30)
    fireEvent.scroll(window)
    expect(open()?.style.top).not.toBe(before)
  })

  it('lets Tab move among its controls', () => {
    expect(tab(screen.getByText('First'))).toBe(true)
    expect(tab(screen.getByText('Last'), true)).toBe(true)
    expect(open()).not.toBeNull()
  })

  it.each([
    ['past the last', 'Last', false],
    ['back before the first', 'First', true],
  ])('closes where Tab goes %s, focus back on its chip', (_, at, shift) => {
    expect(tab(screen.getByText(at), shift)).toBe(false)
    expect(open()).toBeNull()
    expect(document.activeElement).toBe(screen.getByText('Chip'))
  })

  it('closes where focus goes elsewhere by itself, and leaves it there', () => {
    act(() => screen.getByText('Elsewhere').focus())
    expect(open()).toBeNull()
    expect(document.activeElement).toBe(screen.getByText('Elsewhere'))
  })

  it('closes on Escape, focus back on its chip, and on a press outside', () => {
    fireEvent.keyDown(screen.getByText('First'), { key: 'Escape' })
    expect(open()).toBeNull()
    expect(document.activeElement).toBe(screen.getByText('Chip'))
    fireEvent.click(screen.getByText('Chip'))
    fireEvent.pointerDown(screen.getByText('Last'))
    expect(open()).not.toBeNull()
    fireEvent.pointerDown(document.body)
    expect(open()).toBeNull()
  })
})
