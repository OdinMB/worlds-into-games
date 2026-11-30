// The rite or the custom on the Challenge's right page, a slot under the three crew cards drawn on
// their paper and turn, opening with its small label (*Rite*, *Custom*). Filled: the picker chip
// carries the piece's cut-out beside its name, and on a book wider than 860px the piece's words lie
// under it, cut to the card's room (challenge/challenge.css); the chip's tip and the picker's line
// under its title give them whole, so a press reaches them too (ADR-0039, ADR-0043). Empty: a small
// niche and *Add a rite* or *Add a custom*, with the words' room kept by an empty paragraph. The
// card stands the same height, empty or filled, whatever its words, so choosing moves nothing on
// the page.

import type { Piece } from '../api/types'
import { artOf } from '../art'
import { Pick, TipWords } from '../book/controls'
import { EmptyNiche, Pic } from '../book/paper'
import type { Open } from './LoadoutCard'

export function PrepCard({
  label,
  piece,
  art,
  cue,
  ask,
  rot,
  busy,
  onOpen,
}: {
  /** The slot's label: *Rite*, *Custom*. */
  label: string
  /** The chosen piece, or undefined for none. */
  piece: Piece | undefined
  art: Readonly<Record<string, string>>
  /** The chip's cue: *Change rite*, *Change custom*. */
  cue: string
  /** The empty chip's words: *Add a rite*, *Add a custom*. */
  ask: string
  rot: number
  busy: boolean
  /** Opens the slot's picker, or null while a threshold is told. */
  onOpen: Open
}) {
  return (
    <div className={`card prep-card ${piece ? '' : 'empty'}`} style={{ '--rot': `${rot}deg` }}>
      <div className="lab">{label}</div>
      <Pick
        cue={cue}
        label={piece?.name ?? ask}
        className="prep"
        busy={busy}
        before={piece ? <Pic src={artOf(art, piece.id)} className="prep-pic" /> : <EmptyNiche />}
        onOpen={onOpen}
        tip={piece && <TipWords name={piece.name} words={piece.description} />}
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
