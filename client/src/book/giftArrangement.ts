// TEMPORARY comparison (2026-11-29): which way one figure's gifts are arranged, so the owner sees
// both at random: stacked down from the figure's top right, or in a row centred over the bottom of
// the figure. A hash of the member's id mixed with one salt drawn when the module loads, so a
// figure keeps its arrangement through re-renders and the figures reshuffle on reload.
// Once the owner picks, in one commit: delete this file; in CardGifts (book/controls.tsx) delete
// the `data-arrange` line and the `member` prop, which only feeds it, and its argument in both
// callers (challenge/ChallengeSpread.tsx, start/CrewPickPage.tsx); in book.css delete both
// TEMPORARY blocks (the main one by the loadout cards, and the compact book's row rule), folding
// the winner into the plain rules: for "stack", `flex-direction:column` on .card-gifts; for "row",
// its placement on .card-gifts and its compact `bottom` on the compact .card-gifts rule; then name
// the winner in the style kit's Gift badge line.

export type GiftArrangement = 'stack' | 'row'

const SALT = Math.floor(Math.random() * 0x7fffffff)

export function giftArrangement(member: string): GiftArrangement {
  let h = SALT ^ member.length
  for (let i = 0; i < member.length; i++) {
    h = Math.imul(h ^ member.charCodeAt(i), 0x9e3779b1)
    h ^= h >>> 15
  }
  h = Math.imul(h ^ (h >>> 13), 0x85ebca6b)
  h ^= h >>> 16
  return (h & 1) === 0 ? 'stack' : 'row'
}
