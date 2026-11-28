import { describe, expect, it } from 'vitest'

import type { Piece } from '../api/types'
import { shelved } from './shelf'

const piece = (id: string): Piece => ({ id, name: id, description: '', picture: null })
const catalogue = ['a', 'b', 'c', 'd', 'e'].map(piece)

describe('shelved', () => {
  it('puts the pieces the crew know first and those not yet learned after, each in the catalogue’s order', () => {
    const shelf = shelved(catalogue, ['d', 'b'])
    expect(shelf.map((one) => one.piece.id)).toEqual(['b', 'd', 'a', 'c', 'e'])
    expect(shelf.map((one) => one.learned)).toEqual([true, true, false, false, false])
  })

  it('ignores a known id the catalogue lacks, and shelves every piece as not yet learned when the crew know none', () => {
    const two = catalogue.slice(0, 2)
    expect(shelved(two, ['z', 'b']).map((one) => [one.piece.id, one.learned])).toEqual([
      ['b', true],
      ['a', false],
    ])
    expect(shelved(two, []).map((one) => one.learned)).toEqual([false, false])
  })
})
