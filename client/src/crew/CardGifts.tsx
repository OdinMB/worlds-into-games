// A member's gifts over their figure, on a loadout card and a crew pick slot, drawn two ways and
// switched with the compact layout on every page (ADR-0026; `layout-switch` in book/book.css).
// Above a compact book, a badge for each gift with a picture in a row along the bottom of the
// figure, each opening its gift in the page's reading. On a compact book, where that row covered
// half the small bust, one mark at the figure's bottom right, clear of the face, that opens every
// gift in one reading (the owner's decision of 2026-11-29). Nothing where no gift has a picture.

import type { Trait } from '../api/types'
import { artOf, traitArt } from '../art'
import { GiftBadge, GiftsMarkBadge } from '../book/controls'
import type { OpenReading } from '../book/usePicker'
import { giftReading, giftsReading } from './giftReading'
import { giftsMark } from './marks'

const pictured = (trait: Trait) => artOf(traitArt, trait.id) !== undefined

export function CardGifts({
  name,
  traits,
  open,
}: {
  /** Their name, for the badges' and the mark's accessible names and the reading's. */
  name: string
  traits: Trait[]
  open: OpenReading
}) {
  const mark = giftsMark(traits, pictured)
  if (mark === null) return null
  return (
    <>
      <div className="card-gifts whole-only layout-switch">
        {traits.filter(pictured).map((trait) => (
          <GiftBadge key={trait.id} trait={trait} member={name} onOpen={(anchor) => open(anchor, giftReading(trait))} />
        ))}
      </div>
      <GiftsMarkBadge
        face={mark.face}
        more={mark.more}
        gifts={mark.entries.map((entry) => entry.name)}
        member={name}
        className="compact-only layout-switch"
        onOpen={(anchor) => open(anchor, giftsReading(name, mark.entries))}
      />
    </>
  )
}
