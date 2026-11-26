import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { castOpacity, dark, lite, reach, settled, TURN, turnFrames } from './turn'

describe('the page turn’s motion', () => {
  it('swings the spine strip from 0° to 180° over 37 samples', () => {
    const frames = turnFrames()
    expect(frames).toHaveLength(TURN.steps + 1)
    expect(frames).toHaveLength(37)
    expect(frames[0].abs[0]).toBeCloseTo(0)
    expect(frames[frames.length - 1].abs[0]).toBeCloseTo(180)
    const spine = frames.map((frame) => frame.abs[0])
    expect(spine.every((angle, i) => i === 0 || angle >= spine[i - 1])).toBe(true)
  })

  it('bends the outer strips only between the ends', () => {
    const frames = turnFrames()
    for (const frame of [frames[0], frames[frames.length - 1]]) {
      for (const bend of frame.rot.slice(1)) expect(bend).toBeCloseTo(0)
    }
    expect(Math.abs(frames[9].rot[3])).toBeGreaterThan(1)
  })
})

describe('the page turn’s shading', () => {
  it('darkens a face from nothing at 0° to half at 90° and beyond', () => {
    expect(dark(0)).toBeCloseTo(0)
    expect(dark(90)).toBeCloseTo(0.5)
    expect(dark(150)).toBeCloseTo(0.5)
    expect(dark(45)).toBeGreaterThan(0)
    expect(dark(45)).toBeLessThan(0.5)
  })

  it('catches the light most at 38°', () => {
    expect(lite(38)).toBeGreaterThan(lite(37))
    expect(lite(38)).toBeGreaterThan(lite(39))
    expect(lite(38)).toBeCloseTo(0.26)
  })

  it('casts a shadow across the whole page at first and none once the leaf stands upright', () => {
    const frames = turnFrames()
    expect(reach(frames[0], 1)).toBeCloseTo(1)
    const upright = frames[TURN.steps / 2]
    expect(upright.abs[0]).toBeCloseTo(90)
    expect(reach(upright, 1)).toBeCloseTo(0)
  })

  it('keeps the landing page clear until the leaf passes 70°', () => {
    for (const frame of turnFrames()) {
      const angle = frame.abs[0] * 0.4 + frame.abs[frame.abs.length - 1] * 0.6
      if (angle < 70) expect(castOpacity(frame, 'to')).toBe(0)
    }
    expect(Math.max(...turnFrames().map((frame) => castOpacity(frame, 'to')))).toBeGreaterThan(0)
  })
})

describe('settled', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('resolves when the animation ends, before its timer', async () => {
    let end: () => void = () => {}
    const finished = new Promise<void>((resolve) => {
      end = resolve
    })
    let done = false
    void settled({ finished }, 900).then(() => {
      done = true
    })
    await vi.advanceTimersByTimeAsync(100)
    expect(done).toBe(false)
    end()
    await vi.advanceTimersByTimeAsync(0)
    expect(done).toBe(true)
  })

  it('resolves after the animation’s length plus 150 ms when it never ends', async () => {
    let done = false
    void settled({ finished: new Promise<void>(() => {}) }, 900).then(() => {
      done = true
    })
    await vi.advanceTimersByTimeAsync(1049)
    expect(done).toBe(false)
    await vi.advanceTimersByTimeAsync(1)
    expect(done).toBe(true)
  })

  it('resolves when the animation is cancelled', async () => {
    let done = false
    void settled({ finished: Promise.reject(new Error('cancelled')) }, 900).then(() => {
      done = true
    })
    await vi.advanceTimersByTimeAsync(0)
    expect(done).toBe(true)
  })
})
