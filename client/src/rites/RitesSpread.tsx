// The Rites & Customs spread: every rite on the left page and every custom on the right, in the
// catalogue's order, each with its picture and its description (book/Article.tsx): whole on a
// wide book, a chip that reads it on a narrower one. It chooses nothing; the loadout's rite and
// customs are chosen on the Challenge spread.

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
  problems?: string[]
}

function ShelfPage({ side, title, pieces, art, problems }: Shelf) {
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
        }))}
      />
    </Page>
  )
}

export function RitesLeft({ data }: PageArgs) {
  return <ShelfPage side="l" title="Rites" pieces={data.catalogue.rites} art={riteArt} />
}

export function RitesRight({ data }: PageArgs) {
  return (
    <ShelfPage
      side="r"
      title="Customs"
      pieces={data.catalogue.customs}
      art={customArt}
      problems={data.problems}
    />
  )
}
