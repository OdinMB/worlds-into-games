// The mark pinned to an item's entry on the Items spread, for who in this run holds it: each
// walking carrier's bust on a cut sand blob, overlapping when there are several, then one empty
// niche for each spare copy, so two spares read as two. Pictures only; the entry gives a screen
// reader the same in words (`holdingLine`).

import { crewArt } from '../art'
import { EmptyNiche, FigBox } from '../book/paper'
import type { Holders } from './holding'

export function Carriers({ holders }: { holders: Holders }) {
  return (
    <span className="carriers">
      {holders.carriers.map((id) => (
        <span key={id} className="carrier">
          <FigBox src={crewArt[id]} alt="" />
        </span>
      ))}
      {Array.from({ length: holders.spares }, (_, i) => (
        <EmptyNiche key={`spare-${i}`} className="spare" />
      ))}
    </span>
  )
}
