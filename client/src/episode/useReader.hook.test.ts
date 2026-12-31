// @vitest-environment jsdom
import { act, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { BeatEvent, Catalogue, TellingEvent } from '../api/types'
import type { BookData, OpenRun } from '../book/bookData'
import type { Route } from '../book/route'
import { emptyLoadout } from '../challenge/loadout'
import { setPace } from '../settings/pace'
import { member, played, runView, step } from '../testing/fixtures'
import type { PageMeasures } from './measures'
import { initialPlayback, type Playback } from './playback'
import { useReader } from './useReader'

function beat(line: string): TellingEvent {
  const data: BeatEvent = {
    turn: 1,
    actor: 'halima',
    action: 'steps up',
    target: null,
    item: null,
    lights: [],
    line,
    pictures: [],
    close_up: null,
  }
  return { name: 'beat', data }
}

const catalogue: Catalogue = { crew: [], items: [], stances: [], rites: [], customs: [] }
const run = runView([member('halima')], { phase: 'telling' }) as OpenRun
const shown: Route = { kind: 'step', n: 1 }

function book(playback: Playback): BookData {
  return { catalogue, run, playback, form: emptyLoadout, busy: false, problems: [] }
}

/** Step 1's left page reporting `beats` beats of 100px, each fitting it, and its right page. */
function left(beats: number): PageMeasures {
  return { side: 'l', leaf: 1, column: 600, swing: -9, gap: 8, beats: { 1: Array(beats).fill(100) } }
}

const telling = (lines: string[]) => played([step(1), ...lines.map(beat)])

afterEach(() => {
  act(() => setPace('one'))
})

describe('useReader', () => {
  it('shows every streamed beat at once after All at once is chosen mid-telling, and each later one as it arrives', () => {
    setPace('one')
    const navigate = vi.fn()
    const { result, rerender } = renderHook(({ data }) => useReader(data, shown, navigate), {
      initialProps: { data: book(initialPlayback) },
    })
    // a press on the wait does nothing until there is something to read, and then leaves it
    act(() => result.current.reading.advance())
    rerender({ data: book(telling(['a', 'b'])) })
    expect(result.current.reading.view?.waits).toBe(true)
    act(() => result.current.reading.advance())
    expect(result.current.reading.view?.waits).toBe(false)
    act(() => {
      result.current.reading.measure(1, left(2))
      result.current.reading.measure(1, { side: 'r', room: 300 })
    })
    // one beat at a time: the first shows on its own, the second waits for a tap
    expect(result.current.reading.view?.slots).toHaveLength(1)
    rerender({ data: book(telling(['a', 'b', 'c'])) })
    act(() => result.current.reading.measure(1, left(3)))
    expect(result.current.reading.view?.slots).toHaveLength(1)

    act(() => setPace('all'))
    expect(result.current.reading.view?.slots).toHaveLength(3)
    expect(result.current.said).toBe('halima: b halima: c')

    rerender({ data: book(telling(['a', 'b', 'c', 'd'])) })
    act(() => result.current.reading.measure(1, left(4)))
    expect(result.current.reading.view?.slots).toHaveLength(4)
    expect(navigate).not.toHaveBeenCalled()
  })

  it('reads the story of a new Set out from its start, after one at the same threshold was lost', () => {
    const initialProps: { data: BookData; at: Route } = { data: book(telling(['a', 'b'])), at: shown }
    const { result, rerender } = renderHook(({ data, at }) => useReader(data, at, vi.fn()), { initialProps })
    const leaveTheWait = () => act(() => result.current.reading.advance())
    const measure = () =>
      act(() => {
        result.current.reading.measure(1, left(2))
        result.current.reading.measure(1, { side: 'r', room: 300 })
      })
    leaveTheWait()
    measure()
    act(() => result.current.reading.advance())
    expect(result.current.reading.view?.slots).toHaveLength(2)
    // the story is lost, and the road goes on before the same threshold
    const back = runView([member('halima')])
    const lost: TellingEvent = { name: 'untold', data: { failure: 'lost', run: back } }
    rerender({ data: book(played([step(1), beat('a'), beat('b'), lost])), at: shown })
    rerender({ data: { ...book(initialPlayback), run: back as OpenRun }, at: { kind: 'challenge' } })

    const again = { ...run }
    rerender({ data: { ...book(initialPlayback), run: again }, at: shown })
    rerender({ data: { ...book(telling(['c', 'd'])), run: again }, at: shown })
    expect(result.current.reading.view?.waits).toBe(true)
    leaveTheWait()
    measure()
    expect(result.current.reading.view?.slots).toHaveLength(1)
    expect(result.current.said).toBe('halima: c')
  })
})
