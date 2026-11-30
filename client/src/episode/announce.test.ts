import { describe, expect, it } from 'vitest'

import { newlyShown, type Heard } from './announce'

function heard(beats: number, ending = false): Heard {
  return { beats, ending }
}

describe('newlyShown', () => {
  it('names the beats a reveal added since the step was last heard, and the ending once it appears', () => {
    expect(newlyShown(heard(1), heard(2))).toEqual({ from: 1, to: 2, ending: false })
    expect(newlyShown(heard(0), heard(3, true))).toEqual({ from: 0, to: 3, ending: true })
    expect(newlyShown(heard(2), heard(2, true))).toEqual({ from: 2, to: 2, ending: true })
  })

  it('names a step never heard from its first beat, as the page that opens with it', () => {
    expect(newlyShown(undefined, heard(1))).toEqual({ from: 0, to: 1, ending: false })
  })

  it('names nothing when nothing new is shown', () => {
    expect(newlyShown(undefined, heard(0))).toBeNull()
    expect(newlyShown(heard(2), heard(2))).toBeNull()
    expect(newlyShown(heard(2, true), heard(2, true))).toBeNull()
    expect(newlyShown(heard(3, true), heard(1))).toBeNull()
  })
})
