// @vitest-environment jsdom
import { act, cleanup, render } from '@testing-library/react'
import { StrictMode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { PageTurn } from './PageTurn'

/** Lands every leaf under way, as the browser does once its animation has run. */
let land: () => Promise<void>

const onTurn = vi.fn()
const onLanded = vi.fn()

beforeEach(() => {
  let flying: (() => void)[] = []
  land = () =>
    act(async () => {
      for (const finish of flying) finish()
      flying = []
    })
  Element.prototype.animate = function () {
    const finished = new Promise<void>((resolve) => flying.push(resolve))
    return { finished, cancel: () => {} } as unknown as Animation
  }
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }))
  onTurn.mockClear()
  onLanded.mockClear()
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  Reflect.deleteProperty(Element.prototype, 'animate')
})

function spread(frameKey: string, value: string) {
  return (
    <StrictMode>
      <PageTurn
        frameKey={frameKey}
        value={value}
        forward={() => true}
        render={(frame) => ({ left: <p>{frame.value}</p>, right: <p>{frame.value}</p> })}
        onTurn={onTurn}
        onLanded={onLanded}
      />
    </StrictMode>
  )
}

/** The values told as lying open, each once: development mounts everything twice. */
const landed = () => [...new Set(onLanded.mock.calls.map(([value]) => value as string))]

describe('what a page turn tells', () => {
  it('says that a leaf turns, once, and that its spread lies open only when it has landed', async () => {
    const { rerender } = render(spread('a', 'A'))
    expect(onTurn).not.toHaveBeenCalled()
    expect(landed()).toEqual(['A'])
    rerender(spread('b', 'B'))
    expect(onTurn).toHaveBeenCalledTimes(1)
    expect(landed()).toEqual(['A'])
    await land()
    expect(landed()).toEqual(['A', 'B'])
    expect(onTurn).toHaveBeenCalledTimes(1)
  })

  it('tells the spread as it is by the time it lands', async () => {
    const { rerender } = render(spread('a', 'A'))
    rerender(spread('b', 'B'))
    rerender(spread('b', 'B with its ending'))
    await land()
    expect(landed()).toEqual(['A', 'B with its ending'])
  })

  it('tells at once what changes in place, and turns no leaf for it', () => {
    const { rerender } = render(spread('a', 'A'))
    rerender(spread('a', 'A with a beat'))
    expect(landed()).toEqual(['A', 'A with a beat'])
    expect(onTurn).not.toHaveBeenCalled()
  })

  it('opens a new spread at its top on a screen lower than the book, and stays put for a change in place', () => {
    const { rerender } = render(spread('a', 'A'))
    document.documentElement.scrollTop = 40
    rerender(spread('a', 'A with a beat'))
    expect(document.documentElement.scrollTop).toBe(40)
    rerender(spread('b', 'B'))
    expect(document.documentElement.scrollTop).toBe(0)
  })

  it('passes over a spread left before it landed', async () => {
    const { rerender } = render(spread('a', 'A'))
    rerender(spread('b', 'B'))
    rerender(spread('c', 'C'))
    await land()
    expect(landed()).toEqual(['A'])
    expect(onTurn).toHaveBeenCalledTimes(2)
    await land()
    expect(landed()).toEqual(['A', 'C'])
  })
})
