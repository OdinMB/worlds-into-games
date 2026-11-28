// A Rites & Customs page's order: the pieces the crew know first, then those not yet learned at a
// resting place, each group in the catalogue's order, so the page reads what the crew can choose
// before what they might still learn.

import type { Piece } from '../api/types'

/** A piece on its shelf, and whether the crew know it. */
export interface Shelved {
  piece: Piece
  learned: boolean
}

/** The catalogue's `pieces`, those whose ids are in `known` first. */
export function shelved(pieces: Piece[], known: string[]): Shelved[] {
  const have = new Set(known)
  const all = pieces.map((piece) => ({ piece, learned: have.has(piece.id) }))
  return [...all.filter((one) => one.learned), ...all.filter((one) => !one.learned)]
}
