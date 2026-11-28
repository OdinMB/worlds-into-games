import { describe, expect, it } from 'vitest'

import {
  beatPictures,
  challengeArt,
  crewArt,
  customArt,
  itemArt,
  pictureArt,
  riteArt,
} from './art'

describe('pictureArt', () => {
  it('resolves crew, item and challenge pictures to their art', () => {
    expect(pictureArt('crew.halima')).toBe(crewArt.halima)
    expect(pictureArt('item.palm-rope')).toBe(itemArt['palm-rope'])
    expect(pictureArt('challenge.seven-ropes.main')).toBe(
      challengeArt['challenge.seven-ropes.main'],
    )
  })

  it('resolves rite and custom pictures to their art', () => {
    const cases: [string, string | undefined][] = [
      ['rite.salt-ring', riteArt['salt-ring']],
      ['custom.no-true-names', customArt['no-true-names']],
    ]
    for (const [pictureId, art] of cases) {
      expect(art).toBeDefined()
      expect(pictureArt(pictureId)).toBe(art)
    }
  })

  it('has nothing for pictures without art yet, or ids it does not know', () => {
    for (const id of ['mood.dusk', 'vignette.x', 'rite.nobody', 'custom.nobody']) {
      expect(pictureArt(id)).toBeUndefined()
    }
    expect(pictureArt('crew.nobody-here')).toBeUndefined()
    expect(pictureArt('crew.')).toBeUndefined()
  })
})

describe('beatPictures', () => {
  const plate = challengeArt['challenge.seven-ropes.main']

  it('shows the pictures that have art, in order', () => {
    const pictures = ['mood.dusk', 'item.palm-rope', 'crew.musa']
    expect(beatPictures(pictures, crewArt.halima, plate)).toEqual([
      itemArt['palm-rope'],
      crewArt.musa,
    ])
  })

  it("falls back to the actor's portrait, then the challenge's plate", () => {
    expect(beatPictures(['mood.dusk'], crewArt.halima, plate)).toEqual([crewArt.halima])
    expect(beatPictures(['mood.dusk'], undefined, plate)).toEqual([plate])
    expect(beatPictures([], undefined, undefined)).toEqual([])
  })
})
