// One mark or carried item read as an entry, wherever the book reads one: on a crew page's slip or
// in its reading, and in the reading a loadout card's gift badge opens. What it is and its name,
// then its words, then any cost under a dashed rule (a gift's or scar's; a wound's cost is its
// words), with a gift's picture at its left.

import { GiftPic } from '../book/paper'

export function EntryReading({
  kind,
  name,
  line,
  cost,
  trait,
}: {
  kind: string
  name: string
  line: string
  cost?: string
  /** A gift's trait id, for its picture. */
  trait?: string
}) {
  return (
    <div className="mark-read">
      {trait !== undefined && <GiftPic trait={trait} className="er-pic" />}
      <div className="head">
        <span className="lab terra">{kind}</span>
        <h3 className="trait">{name}</h3>
      </div>
      <p className="line">{line}</p>
      {cost !== undefined && (
        <p className="cost">
          <span className="lab">Cost</span>&ensp;<i>{cost}</i>
        </p>
      )}
    </div>
  )
}
