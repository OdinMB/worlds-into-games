// @vitest-environment jsdom
import { act, cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { SetOut } from './controls'

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe('a waiting Set out', () => {
  it('shows why on a press for four seconds, a second press starting them afresh', () => {
    const onClick = vi.fn()
    const { getByRole } = render(
      <SetOut busy={false} why="Choose who steps forward" onClick={onClick}>
        Set out
      </SetOut>,
    )
    const button = getByRole('button')
    fireEvent.click(button)
    expect(button.classList.contains('told')).toBe(true)
    act(() => vi.advanceTimersByTime(3000))
    fireEvent.click(button)
    act(() => vi.advanceTimersByTime(3000))
    expect(button.classList.contains('told')).toBe(true)
    act(() => vi.advanceTimersByTime(1000))
    expect(button.classList.contains('told')).toBe(false)
    expect(onClick).not.toHaveBeenCalled()
  })
})
