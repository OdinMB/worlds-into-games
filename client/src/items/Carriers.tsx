// The mark pinned to an item's entry on the Items spread, for who in this run carries it: each
// walking carrier's bust on a cut sand blob, overlapping when there are several. A spare copy
// draws nothing; the entry gives a screen reader the carriers and the spares in words
// (`holdingLine`). Over a written-out slip each bust is a bare-icon pick (ADR-0028): its cue tag
// names the carrier on hover and keyboard focus, and pressing it opens their reading. Inside an
// entry's chip, itself a button, the busts are pictures only, each naming its carrier on hover,
// and the chip's reading names them in words.

import { crewArt } from '../art'
import { CarrierBadge } from '../book/controls'
import type { Names } from '../book/names'
import { CrewPic, FigBox } from '../book/paper'
import type { OpenReading, ReadingSpec } from '../book/usePicker'
import type { Holders } from './holding'

/** A carrier read: their picture, name and old trade. */
function carrierReading(member: string, named: Names): ReadingSpec {
  const name = named.crew(member)
  return {
    label: name,
    body: (
      <div className="mark-read">
        <CrewPic member={member} className="er-pic" />
        <div className="head">
          <h3 className="trait">{name}</h3>
        </div>
        <p className="line who">{named.member(member)?.old_trade}</p>
      </div>
    ),
  }
}

export function Carriers({
  holders,
  item,
  named,
  open,
}: {
  holders: Holders
  /** The item's name, for each bust's accessible name. */
  item: string
  named: Names
  /** The page's picker where the busts are picks; null inside a chip, where they are pictures. */
  open: OpenReading | null
}) {
  return (
    <span className="carriers">
      {holders.carriers.map((id) => {
        const name = named.crew(id)
        const bust = <FigBox src={crewArt[id]} alt="" className="bust" />
        // inside the chip a bust is a pick's look without its button, so its cue tag names the
        // carrier on hover as the slip's busts do
        return open === null ? (
          <span key={id} className="pick carrier" data-cue={name}>
            {bust}
          </span>
        ) : (
          <CarrierBadge key={id} name={name} item={item} onOpen={(anchor) => open(anchor, carrierReading(id, named))}>
            {bust}
          </CarrierBadge>
        )
      })}
    </span>
  )
}
