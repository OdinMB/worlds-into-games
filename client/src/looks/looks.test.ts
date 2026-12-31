// What every look must hand the book: a build takes in one look only, so a look that lacks one of these would
// fail in its own world alone, where a story is kept or a paper is cut.

import { describe, expect, it } from 'vitest'

const LOOKS = Object.entries(import.meta.glob<Record<string, unknown>>('./*/index.ts', { eager: true }))

describe('every look', () => {
  it.each(LOOKS)('%s names the two fonts a kept story is set in, and its outlines', (_, look) => {
    expect(look.faces).toEqual({ title: expect.stringMatching(/\.woff2/), text: expect.stringMatching(/\.woff2/) })
    expect(look.outlines).toBeTypeOf('object')
  })
})
