import { describe, expect, it } from 'vitest'

import { beatPictures, challengeArt, crewArt, itemArt, pictureArt } from './art'

describe('pictureArt', () => {
  it('resolves crew, item and challenge pictures to their art', () => {
    expect(pictureArt('crew.halima')).toBe(crewArt.halima)
    expect(pictureArt('item.palm-rope')).toBe(itemArt['palm-rope'])
    expect(pictureArt('challenge.seven-ropes.main')).toBe(
      challengeArt['challenge.seven-ropes.main'],
    )
  })

  it('has nothing for pictures without art yet, or ids it does not know', () => {
    for (const id of ['mood.dusk', 'rite.salt-ring', 'custom.no-true-names', 'vignette.x']) {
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
