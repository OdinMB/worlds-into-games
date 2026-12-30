// Which rites and customs the crew have to choose from: only the pieces the run knows, in the
// catalogue's order, on the Rites & Customs pages and in the loadout's pickers (challenge/loadout.ts).
// What a resting place can still teach is pictured on the Rest spread, not here.

import type { Piece } from '../api/types'

/** The catalogue's `pieces` whose ids are in `known`, in the catalogue's order. */
export function knownPieces(pieces: Piece[], known: string[]): Piece[] {
  const have = new Set(known)
  return pieces.filter((piece) => have.has(piece.id))
}
