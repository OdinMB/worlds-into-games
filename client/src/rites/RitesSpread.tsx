// The Rites & Customs spread: every rite on the left page and every custom on the right, in the
// catalogue's order (all of them are open every night), each with its picture and its
// description (book/Article.tsx): whole on a paper slip on a wide book, a chip that reads it on a
// narrower one. The rite and the custom chosen for the coming threshold are marked, with an
// italic line naming it: the loadout as the player chooses it at the night, the one sent during
// a telling, none after a reload (the form is empty then, as the wait shows). It chooses
// nothing; the loadout's rite and custom are chosen on the Challenge spread.

import type { Piece } from '../api/types'
import { artOf, customArt, riteArt } from '../art'
import { Articles } from '../book/Article'
import { Page, type Side } from '../book/Book'
import { Cartouche } from '../book/paper'
import type { PageArgs } from '../book/spread'

interface Shelf {
  side: Side
  title: string
  pieces: Piece[]
  art: Readonly<Record<string, string>>
  /** The piece chosen for the coming threshold, if any. */
  chosen: string | null
  /** The coming threshold's challenge, for the chosen piece's line. */
  challenge: string
  problems?: string[]
}

function ShelfPage({ side, title, pieces, art, chosen, challenge, problems }: Shelf) {
  const start = side === 'l'
  return (
    <Page side={side} view="rites" problems={problems}>
      <Cartouche>
        <h2 className="title" tabIndex={start ? -1 : undefined} data-start={start || undefined}>
          {title}
        </h2>
      </Cartouche>
      <Articles
        entries={pieces.map((piece) => ({
          id: piece.id,
          picture: artOf(art, piece.id),
          name: piece.name,
          words: piece.description,
          chosen: piece.id === chosen,
          meta: piece.id === chosen ? `Chosen for ${challenge}` : undefined,
        }))}
      />
    </Page>
  )
}

export function RitesLeft({ data }: PageArgs) {
  return (
    <ShelfPage
      side="l"
      title="Rites"
      pieces={data.catalogue.rites}
      art={riteArt}
      chosen={data.form.rite}
      challenge={data.run.next.challenge.name}
    />
  )
}

export function RitesRight({ data }: PageArgs) {
  return (
    <ShelfPage
      side="r"
      title="Customs"
      pieces={data.catalogue.customs}
      art={customArt}
      chosen={data.form.custom}
      challenge={data.run.next.challenge.name}
      problems={data.problems}
    />
  )
}
