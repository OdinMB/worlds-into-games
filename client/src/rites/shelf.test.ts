import { describe, expect, it } from 'vitest'

import type { Piece } from '../api/types'
import { knownPieces } from './shelf'

const piece = (id: string): Piece => ({ id, name: id, description: '', picture: null })
const catalogue = ['a', 'b', 'c', 'd', 'e'].map(piece)
const ids = (pieces: Piece[]) => pieces.map((one) => one.id)

describe('knownPieces', () => {
  it('keeps only the pieces the run knows, in the catalogue’s order whatever order they were learned in', () => {
    expect(ids(knownPieces(catalogue, ['d', 'b']))).toEqual(['b', 'd'])
  })

  it('ignores a known id the catalogue lacks, and keeps nothing when the run knows none', () => {
    expect(ids(knownPieces(catalogue, ['z', 'e']))).toEqual(['e'])
    expect(knownPieces(catalogue, [])).toEqual([])
  })
})
