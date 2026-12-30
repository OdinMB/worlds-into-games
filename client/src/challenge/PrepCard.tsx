// The rite or the custom on the Challenge's right page, a slot under the three crew cards drawn on
// their paper and turn, opening with its small label (*Rite*, *Custom*). Filled: the picker chip
// carries the piece's cut-out beside its name, and on a book wider than 860px the piece's words lie
// under it, cut to the card's room (challenge/challenge.css); the chip's tip and the picker's line
// under its title give them whole, so a press reaches them too (ADR-0039, ADR-0043). Empty: a small
// niche and *Add a rite* or *Add a custom*, with the words' room kept by an empty paragraph. The
// card stands the same height, empty or filled, whatever its words, so choosing moves nothing on
// the page.

import type { Piece } from '../api/types'
import { Pick, PieceTip } from '../book/controls'
import { EmptyNiche, Pic } from '../book/paper'
import { prepRef } from '../world/pictures'
import { capital, type Kind } from '../world/world'
import type { Open } from './LoadoutCard'

export function PrepCard({
  kind,
  piece,
  rot,
  busy,
  onOpen,
}: {
  /** What the world calls the slot's pieces, for its label, cue and empty chip: *Rite*, *Change rite*,
   * *Add a rite*. */
  kind: Kind
  /** The chosen piece, or undefined for none. */
  piece: Piece | undefined
  rot: number
  busy: boolean
  /** Opens the slot's picker, or null while a threshold is told. */
  onOpen: Open
}) {
  const ask = `Add ${kind.a}`
  return (
    <div className={`card prep-card ${piece ? '' : 'empty'}`} style={{ '--rot': `${rot}deg` }}>
      <div className="lab">{capital(kind.one)}</div>
      <Pick
        cue={`Change ${kind.one}`}
        label={piece?.name ?? ask}
        className="prep"
        busy={busy}
        before={piece ? <Pic of={prepRef(piece.id)} className="prep-pic" /> : <EmptyNiche />}
        onOpen={onOpen}
        tip={piece && <PieceTip piece={piece} />}
      >
        {piece ? <span className="pn">{piece.name}</span> : <span className="empty-t">{ask}</span>}
      </Pick>
      {/* the words, cut to their room, which an empty card keeps too; a screen reader hears them
          whole as the chip's description while the chip is a button with its tip, and here while
          it is still */}
      <p className="prep-words" aria-hidden={!piece || onOpen !== null || undefined}>
        {piece?.description}
      </p>
    </div>
  )
}
