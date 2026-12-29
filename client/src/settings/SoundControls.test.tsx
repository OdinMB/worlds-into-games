// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { player } from '../audio/player'
import { getSound, setSound } from '../audio/sound'
import { words } from '../world/world'
import { SoundControls } from './SoundControls'

const played = vi.spyOn(player, 'play')

beforeEach(() => {
  setSound({ on: true, music: 6, effects: 8 })
  played.mockClear()
  render(<SoundControls />)
})

afterEach(cleanup)

const music = () => screen.getByRole<HTMLInputElement>('slider', { name: words.music })
const effects = () => screen.getByRole<HTMLInputElement>('slider', { name: 'Effects' })
const whole = () => screen.getByRole('switch', { name: /Sound/ })

/** A slider moved to `value` and let go, as the browser reports it. */
function set(slider: HTMLInputElement, value: number) {
  fireEvent.input(slider, { target: { value: String(value) } })
  act(() => void slider.dispatchEvent(new Event('change')))
}

describe('the sound controls', () => {
  it('switch sound off without a sound, and on again with one', () => {
    expect(whole().getAttribute('aria-checked')).toBe('true')
    fireEvent.click(whole())
    expect(getSound().on).toBe(false)
    expect(whole().getAttribute('aria-checked')).toBe('false')
    expect(played).not.toHaveBeenCalled()
    fireEvent.click(whole())
    expect(getSound().on).toBe(true)
    expect(played).toHaveBeenCalledExactlyOnceWith({ kind: 'choice' })
  })

  it('set each volume on its own, the effects sounding once their slider is let go', () => {
    set(music(), 3)
    expect(getSound()).toEqual({ on: true, music: 3, effects: 8 })
    fireEvent.input(effects(), { target: { value: '5' } })
    expect(played).not.toHaveBeenCalled()
    set(effects(), 9)
    expect(getSound()).toEqual({ on: true, music: 3, effects: 9 })
    expect(played).toHaveBeenCalledTimes(1)
  })

  it('say each volume in words', () => {
    expect(music().getAttribute('aria-valuetext')).toBe('6 of 10')
    set(music(), 0)
    expect(music().getAttribute('aria-valuetext')).toBe('off')
  })
})
