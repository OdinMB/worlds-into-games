// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { keepRun, ownRun } from '../api/ownRun'
import { player } from '../audio/player'
import { memoryStorage } from '../testing/storage'
import { BookBoundary } from './BookBoundary'

const ID = '0123456789abcdef0123456789abcdef'
const reload = vi.fn()

beforeEach(() => {
  reload.mockClear()
  vi.stubGlobal('localStorage', memoryStorage())
  // React says on the console what it caught.
  vi.spyOn(console, 'error').mockImplementation(() => {})
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

function Torn(): never {
  throw new Error('no such page')
}

const broken = () =>
  render(
    <BookBoundary reload={reload}>
      <Torn />
    </BookBoundary>,
  )
const press = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const LEAVE = 'Begin a new run'

describe('a book that cannot be drawn', () => {
  it('gives way to a page that keeps the run and reloads', () => {
    keepRun(ID)
    broken()
    expect(screen.getByRole('alert')).toBeTruthy()
    expect(reload).not.toHaveBeenCalled()
    expect(ownRun()).toBe(ID)
    press('Reload the page')
    expect(reload).toHaveBeenCalledTimes(1)
    expect(ownRun()).toBe(ID)
  })

  it('reloads where the run stands, not on the spread that would not open', () => {
    keepRun(ID)
    window.location.hash = '#rites'
    broken()
    reload.mockImplementationOnce(() => expect(window.location.hash).toBe(''))
    press('Reload the page')
    expect(reload).toHaveBeenCalledTimes(1)
    expect(window.location.hash).toBe('')
  })

  it('forgets the run once the player leaves it, before it reloads', () => {
    keepRun(ID)
    broken()
    reload.mockImplementationOnce(() => expect(ownRun()).toBeNull())
    press(LEAVE)
    expect(reload).toHaveBeenCalledTimes(1)
    expect(ownRun()).toBeNull()
  })

  it('leaves alone a run a second tab has begun meanwhile', () => {
    keepRun(ID)
    broken()
    const other = 'f'.repeat(32)
    keepRun(other)
    press(LEAVE)
    expect(ownRun()).toBe(other)
  })

  it('stops the sound, which it has nothing to switch off with', () => {
    const stop = vi.spyOn(player, 'stop')
    broken()
    expect(stop).toHaveBeenCalled()
  })

  it('offers no run to leave where this browser has none', () => {
    broken()
    expect(screen.getAllByRole('button').map((button) => button.textContent)).toEqual(['Reload the page'])
  })
})

it('a book that can be drawn is drawn', () => {
  render(<BookBoundary>The first page</BookBoundary>)
  expect(screen.getByText('The first page')).toBeTruthy()
  expect(screen.queryByRole('alert')).toBeNull()
})
