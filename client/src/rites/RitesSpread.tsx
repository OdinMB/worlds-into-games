// The Rites & Customs spread, titled in the world's own names for them: the rites the run knows on
// the left page and the customs it knows on the right, in the catalogue's order (rites/shelf.ts); what a resting place may still teach is
// pictured on the Rest spread. Each with its picture and its description (book/Article.tsx):
// whole on a paper slip on a wide book, a chip that reads it on a narrower one. The rite and the
// custom chosen for the coming threshold are marked, with an italic line naming it: the loadout as
// the player chooses it, the one sent during a telling, none after a reload (the form is empty
// then, as the wait shows). It chooses nothing; the loadout's rite and custom are chosen on the
// Challenge spread.

import type { Piece } from '../api/types'
import { Articles, type Entry } from '../book/Article'
import { Page, type Side } from '../book/Book'
import { Cartouche } from '../book/paper'
import type { PageArgs } from '../book/spread'
import { prepRef } from '../world/pictures'
import { kinds, titled } from '../world/world'
import { knownPieces } from './shelf'

interface Shelf {
  side: Side
  title: string
  pieces: Piece[]
  /** The ids of those the crew know. */
  known: string[]
  /** The piece chosen for the coming threshold, if any. */
  chosen: string | null
  /** The coming threshold's challenge, for the chosen piece's line. */
  challenge: string
  problems?: string[]
}

function ShelfPage({ side, title, pieces, known, chosen, challenge, problems }: Shelf) {
  const start = side === 'l'
  const entries = knownPieces(pieces, known).map((piece): Entry => {
    const picked = piece.id === chosen
    return {
      id: piece.id,
      picture: prepRef(piece.id),
      name: piece.name,
      words: piece.description,
      chosen: picked,
      meta: picked ? `Chosen for ${challenge}` : undefined,
    }
  })
  return (
    <Page side={side} view="rites" problems={problems}>
      <Cartouche>
        <h2 className="title" tabIndex={start ? -1 : undefined} data-start={start || undefined}>
          {title}
        </h2>
      </Cartouche>
      <Articles entries={entries} />
    </Page>
  )
}

export function RitesLeft({ data }: PageArgs) {
  return (
    <ShelfPage
      side="l"
      title={titled(kinds.rite.many)}
      pieces={data.catalogue.rites}
      known={data.run.rites}
      chosen={data.form.rite}
      challenge={data.run.next.challenge.name}
    />
  )
}

export function RitesRight({ data }: PageArgs) {
  return (
    <ShelfPage
      side="r"
      title={titled(kinds.custom.many)}
      pieces={data.catalogue.customs}
      known={data.run.customs}
      chosen={data.form.custom}
      challenge={data.run.next.challenge.name}
      problems={data.problems}
    />
  )
}
