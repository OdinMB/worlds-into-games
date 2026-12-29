// Salt Caravan has every sound. What a world without one hears is player.test.ts's.
import { describe, expect, it } from 'vitest'

import { book, catalogue } from '../world/world'
import { COMMON, fileOf, LOOPS, outcomeEffect } from './files'

const challenges = Object.keys(import.meta.glob('@world/challenges/*.yaml')).map((path) =>
  path.replace(/^.*\/|\.yaml$/g, ''),
)

describe('the sound files', () => {
  it('has a sound for every crew member, by their id', () => {
    expect(catalogue.crew.length).toBeGreaterThan(0)
    for (const { id } of catalogue.crew) {
      expect(fileOf({ kind: 'crew', member: id }), id).toContain(`/sounds/crew/${id}.mp3`)
    }
  })

  it('has a sound for every challenge, by its id', () => {
    expect(challenges.length).toBeGreaterThan(0)
    for (const challenge of challenges) {
      expect(fileOf({ kind: 'encounter', challenge }), challenge).toContain(`/sounds/encounters/${challenge}.mp3`)
    }
  })

  it('has the loops, by their names, with the lengths the book gives', () => {
    for (const name of ['road', 'reading', 'background'] as const) {
      expect(LOOPS[name]?.file).toContain(`/sounds/music/${name}.mp3`)
      expect(LOOPS[name]?.seconds).toBe(book.loops[name].seconds)
      expect(LOOPS[name]?.seconds).toBeGreaterThan(0)
    }
  })

  it('has the effects that belong to no content: Set out from the world, the others from the engine', () => {
    for (const effect of COMMON) {
      const from = effect.kind === 'set-out' ? '/sounds/set-out.mp3' : '/audio/shared/'
      expect(fileOf(effect), effect.kind).toContain(from)
    }
  })

  // world_kit/assets.py lists the same files; test_world_kit.py compares it with Salt Caravan's.
  it('are all of the world’s, with none left over', () => {
    const inWorld = (path: string) => path.replace(/^.*\/sounds\/|\?.*$/g, '')
    const effects = [
      ...catalogue.crew.map(({ id }) => fileOf({ kind: 'crew', member: id })),
      ...challenges.map((challenge) => fileOf({ kind: 'encounter', challenge })),
      fileOf({ kind: 'set-out' }),
      ...Object.values(LOOPS).map((loop) => loop?.file),
    ]
    const files = Object.keys(import.meta.glob(['@world/sounds/*', '@world/sounds/*/*'])).map(inWorld)
    expect(files.sort()).toEqual(effects.map((file) => inWorld(file ?? 'none')).sort())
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
