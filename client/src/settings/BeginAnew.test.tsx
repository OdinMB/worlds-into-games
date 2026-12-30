// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { words } from '../world/world'
import { BeginAnew } from './BeginAnew'

beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    },
  )
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const ask = () => fireEvent.click(screen.getByRole('button', { name: 'Begin a new run' }))
const choose = (name: string) =>
  fireEvent.click(within(screen.getByRole('dialog', { name: 'End this run?' })).getByRole('button', { name }))

describe('beginning a new run over an open one', () => {
  it('ends the run only on the choice that says so', () => {
    const onEnd = vi.fn()
    render(<BeginAnew disabled={false} onEnd={onEnd} />)
    ask()
    expect(onEnd).not.toHaveBeenCalled()
    choose(words.keep_run)
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(onEnd).not.toHaveBeenCalled()

    ask()
    choose('End it and choose a new crew')
    expect(onEnd).toHaveBeenCalledTimes(1)
  })

  it('asks nothing while it waits', () => {
    render(<BeginAnew disabled onEnd={vi.fn()} />)
    ask()
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})
