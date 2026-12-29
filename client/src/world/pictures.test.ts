// Salt Caravan has a file for every picture, so what has none here is a piece it does not know: a
// newcomer to the crew, a threshold nobody drew.
import { describe, expect, it, vi } from 'vitest'

import type { BeatEvent } from '../api/types'
import { crewEntry } from '../testing/fixtures'
import { beatPicture, bestOf, fileOf, prepRef, refOf, type PictureRef } from './pictures'
import { catalogue } from './world'

/** The catalogue holds neither challenges, whose files are named by their ids, nor places. */
const CHALLENGES = Object.keys(import.meta.glob('@world/challenges/*.yaml')).map((path) =>
  path.replace(/^.*\/|\.yaml$/g, ''),
)
const PLACES = ['herders-camp', 'homeward-caravan', 'kept-well', 'palm-oasis', 'ruined-waystation', 'salt-market']
const BOOK = ['camp', 'company', 'arch', 'token', 'set-out', 'here-mark', 'rest-mark', 'end-mark'] as const

vi.mock('./world', async (original) => {
  const real = await original<typeof import('./world')>()
  const catalogue = { ...real.catalogue, crew: [...real.catalogue.crew, crewEntry('newcomer', 'Newcomer')] }
  return { ...real, catalogue }
})

describe('the file of a picture', () => {
  it('is WebP before PNG before SVG', () => {
    const files = new Map([
      ['crew/a.svg', 'a.svg'],
      ['crew/a.png', 'a.png'],
      ['crew/a.webp', 'a.webp'],
      ['crew/b.svg', 'b.svg'],
      ['crew/b.png', 'b.png'],
      ['crew/c.svg', 'c.svg'],
    ])
    expect(['crew/a', 'crew/b', 'crew/c', 'crew/d'].map((path) => bestOf(files, path))).toEqual([
      'a.webp',
      'b.png',
      'c.svg',
      undefined,
    ])
  })

  it('is found for every kind of thing, by its id', () => {
    expect(fileOf({ kind: 'crew', id: 'halima' })).toMatch(/pictures\/crew\/halima\.webp/)
    expect(fileOf({ kind: 'item', id: 'palm-rope' })).toMatch(/pictures\/items\/palm-rope\.webp/)
    expect(fileOf({ kind: 'gift', id: 'halima-camel-tongue' })).toMatch(/pictures\/gifts\//)
    expect(fileOf({ kind: 'rite', id: 'salt-ring' })).toMatch(/pictures\/rites\//)
    expect(fileOf({ kind: 'custom', id: 'no-true-names' })).toMatch(/pictures\/customs\//)
    expect(fileOf({ kind: 'challenge', id: 'seven-ropes' })).toMatch(/pictures\/challenges\/seven-ropes\.webp/)
    expect(fileOf({ kind: 'place', id: 'salt-market' })).toMatch(/pictures\/places\//)
    expect(fileOf({ kind: 'book', id: 'here-mark' })).toMatch(/pictures\/book\/here-mark\.svg/)
    expect(fileOf({ kind: 'crew', id: 'newcomer' })).toBeUndefined()
  })

  it('is there for everything Salt Caravan has, and no file is left over, since a misnamed one is no error', () => {
    const { crew, items, rites, customs } = catalogue
    const members = crew.filter((member) => member.id !== 'newcomer')
    const gifts = members.flatMap((member) => member.traits)
    const all: PictureRef[] = [
      ...members.map(({ id }) => ({ kind: 'crew', id }) as const),
      ...gifts.map(({ id }) => ({ kind: 'gift', id }) as const),
      ...items.map(({ id }) => ({ kind: 'item', id }) as const),
      ...rites.map(({ id }) => ({ kind: 'rite', id }) as const),
      ...customs.map(({ id }) => ({ kind: 'custom', id }) as const),
      ...CHALLENGES.map((id) => ({ kind: 'challenge', id }) as const),
      ...PLACES.map((id) => ({ kind: 'place', id }) as const),
      ...BOOK.map((id) => ({ kind: 'book', id }) as const),
    ]
    expect(gifts.length).toBeGreaterThan(0)
    expect(CHALLENGES.length).toBeGreaterThan(0)
    expect(all.filter((of) => fileOf(of) === undefined)).toEqual([])
    // world_kit/assets.py lists the same files; test_world_kit.py compares it with Salt Caravan's.
    const inWorld = (path: string) => path.replace(/^.*\/pictures\/|\?.*$/g, '')
    const reached = new Set(all.map((of) => inWorld(fileOf(of)!)))
    const files = Object.keys(import.meta.glob('@world/pictures/*/*')).map(inWorld)
    expect(files.filter((file) => !reached.has(file))).toEqual([])
  })
})

describe('what a picture id shows', () => {
  it('is a piece, a member or a challenge', () => {
    expect(refOf('crew.halima')).toEqual({ kind: 'crew', id: 'halima' })
    expect(refOf('item.palm-rope')).toEqual({ kind: 'item', id: 'palm-rope' })
    expect(refOf('rite.salt-ring')).toEqual({ kind: 'rite', id: 'salt-ring' })
    expect(refOf('custom.no-true-names')).toEqual({ kind: 'custom', id: 'no-true-names' })
    expect(refOf('challenge.seven-ropes.main')).toEqual({ kind: 'challenge', id: 'seven-ropes' })
  })

  it('is nothing for a mood, a vignette and what is no picture id', () => {
    for (const id of ['mood.dusk', 'vignette.x', 'crew.', 'crew', '', 'constructor.x']) expect(refOf(id), id).toBeNull()
  })
})

describe('a rite or a custom by its id alone', () => {
  it('is told apart by the catalogue', () => {
    expect(prepRef('salt-ring')).toEqual({ kind: 'rite', id: 'salt-ring' })
    expect(prepRef('no-true-names')).toEqual({ kind: 'custom', id: 'no-true-names' })
  })
})

describe('a beat’s picture', () => {
  const beat = (change: Partial<BeatEvent>) => ({ actor: 'musa', pictures: [], close_up: null, ...change })
  const drawn = { id: 'seven-ropes' }
  const undrawn = { id: 'nobody-drew-it' }

  it('is the item shown close up, where it has a file', () => {
    const close = beat({ close_up: 'palm-rope', pictures: ['crew.halima'] })
    expect(beatPicture(close, drawn)).toEqual({ of: { kind: 'item', id: 'palm-rope' }, close: true })
    const missing = beat({ close_up: 'no-such-thing', pictures: ['crew.halima'] })
    expect(beatPicture(missing, drawn)).toEqual({ of: { kind: 'crew', id: 'halima' }, close: false })
  })

  it('is else the first it lists that has a file, moods and undrawn pieces passed over', () => {
    const listed = beat({ pictures: ['mood.dusk', 'crew.newcomer', 'item.palm-rope', 'crew.halima'] })
    expect(beatPicture(listed, drawn).of).toEqual({ kind: 'item', id: 'palm-rope' })
  })

  it('is else the actor’s file, then the challenge’s, even for an actor nobody drew', () => {
    expect(beatPicture(beat({ pictures: ['mood.dusk'] }), drawn).of).toEqual({ kind: 'crew', id: 'musa' })
    expect(beatPicture(beat({ actor: 'newcomer' }), drawn).of).toEqual({ kind: 'challenge', id: 'seven-ropes' })
    expect(beatPicture(beat({ actor: 'seven-ropes' }), drawn).of).toEqual({ kind: 'challenge', id: 'seven-ropes' })
  })

  it('is else drawn: the actor where they are of the crew, the challenge where not', () => {
    const pictures = ['mood.dusk', 'challenge.nobody-drew-it.main']
    expect(beatPicture(beat({ actor: 'newcomer', pictures }), undrawn).of).toEqual({ kind: 'crew', id: 'newcomer' })
    expect(beatPicture(beat({ actor: 'nobody-drew-it', pictures }), undrawn).of).toEqual({
      kind: 'challenge',
      id: 'nobody-drew-it',
    })
  })
})
