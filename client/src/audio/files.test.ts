import { describe, expect, it } from 'vitest'

import { catalogue } from '../api/catalogue'
import { challengeArt } from '../art'
import { COMMON, fileOf, LOOPS, outcomeEffect } from './files'

const served = new Set(
  Object.keys(import.meta.glob('/public/audio/**/*.mp3')).map((path) => path.replace(/^\/public/, '')),
)

describe('the sound files', () => {
  it('has a sound that is there for every crew member', () => {
    expect(catalogue.crew.length).toBeGreaterThan(0)
    for (const { id } of catalogue.crew) expect(served).toContain(fileOf({ kind: 'crew', member: id }))
  })

  it('has a sound that is there for every challenge', () => {
    const challenges = Object.keys(challengeArt).map((picture) => picture.split('.')[1])
    for (const challenge of challenges) expect(served).toContain(fileOf({ kind: 'encounter', challenge }))
  })

  it('has the loops and the effects that belong to no content', () => {
    for (const loop of Object.values(LOOPS)) expect(served).toContain(loop.file)
    for (const effect of COMMON) expect(served).toContain(fileOf(effect))
  })

  it('gives none for content without a sound', () => {
    expect(fileOf({ kind: 'crew', member: 'a-stranger' })).toBeNull()
    expect(fileOf({ kind: 'encounter', challenge: 'c' })).toBeNull()
  })
})

describe("a consequence's sound", () => {
  it('is the grave one before gained or lost', () => {
    const of = (kind: 'gained' | 'lost', grave: boolean) => outcomeEffect({ name: '', target: null, kind, grave }).kind
    expect(of('gained', false)).toBe('gained')
    expect(of('lost', false)).toBe('lost')
    expect(of('lost', true)).toBe('grave')
  })
})
