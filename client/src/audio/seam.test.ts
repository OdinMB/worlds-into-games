import { describe, expect, it } from 'vitest'

import { seamless } from './seam'

/** A slow wave that stands somewhere else at its end than at its start. */
const wave = Float32Array.from({ length: 1000 }, (_, i) => Math.sin(i / 60))
const steps = (samples: Float32Array) => Array.from(samples.slice(1), (sample, i) => Math.abs(sample - samples[i]))

describe('a sound made seamless', () => {
  it('is shorter by the overlap, and unchanged where nothing is blended', () => {
    const loop = seamless(wave, 200)
    expect(loop).toHaveLength(800)
    expect(loop.slice(200)).toEqual(wave.slice(200, 800))
  })

  it('goes on after its last sample with the one that followed it', () => {
    const loop = seamless(wave, 200)
    expect(loop[799]).toBe(wave[799])
    expect(loop[0]).toBeCloseTo(wave[800])
  })

  it('has no jump, neither where it turns nor where the blend ends', () => {
    const loop = seamless(wave, 200)
    const twice = Float32Array.from([...loop, ...loop])
    expect(Math.abs(wave[999] - wave[0])).toBeGreaterThan(0.5)
    expect(twice).toHaveLength(1600)
    expect(Math.max(...steps(twice))).toBeLessThan(0.05)
  })

  it('keeps each side at 0.7 of its height in the middle, where unlike sounds add up to one as loud', () => {
    const ending = Float32Array.from({ length: 1000 }, (_, i) => (i < 500 ? 0 : 1))
    const starting = Float32Array.from({ length: 1000 }, (_, i) => (i < 500 ? 1 : 0))
    expect(seamless(ending, 200)[100]).toBeCloseTo(Math.SQRT1_2)
    expect(seamless(starting, 200)[100]).toBeCloseTo(Math.SQRT1_2)
  })

  it('leaves the silence that pads an mp3 unheard', () => {
    const padded = Float32Array.from({ length: 1000 }, (_, i) => (i < 20 || i >= 980 ? 0 : 0.5))
    expect(Math.min(...seamless(padded, 200))).toBeGreaterThan(0.45)
  })

  it('blends no more than half of a sound shorter than two overlaps', () => {
    expect(seamless(wave.slice(0, 300), 200)).toHaveLength(150)
    expect(seamless(new Float32Array(0), 200)).toHaveLength(0)
  })

  it('leaves the sound it was given alone', () => {
    const given = wave.slice()
    seamless(given, 200)
    expect(given).toEqual(wave)
  })
})
