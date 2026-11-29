// A Rites & Customs page's selection: only the pieces the run knows, in the catalogue's order.
// What a resting place can still teach is pictured on the Rest spread, not here.

import type { Piece } from '../api/types'

/** The catalogue's `pieces` whose ids are in `known`, in the catalogue's order. */
export function knownPieces(pieces: Piece[], known: string[]): Piece[] {
  const have = new Set(known)
  return pieces.filter((piece) => have.has(piece.id))
}
