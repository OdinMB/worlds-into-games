import { describe, expect, it } from 'vitest'

import { firstFit } from './useFit'

describe('firstFit', () => {
  it('keeps the full size where it fits', () => {
    expect(firstFit(() => true)).toBe(1)
  })

  it('takes the largest share that fits', () => {
    expect(firstFit((share) => share <= 0.9, [1, 0.94, 0.88, 0.82])).toBe(0.88)
  })

  it('keeps the smallest where nothing fits', () => {
    expect(firstFit(() => false, [1, 0.9, 0.8])).toBe(0.8)
  })
})
