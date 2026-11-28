// The Rites & Customs spread: every rite on the left page and every custom on the right, those
// the crew know first and those not yet learned after them, subdued with an italic *Not yet
// learned*, as a resting place may teach them (rites/shelf.ts), each group in the catalogue's
// order; each with its picture and its description (book/Article.tsx): whole on a paper slip on a
// wide book, a chip that reads it on a narrower one. The rite and the custom chosen for the coming
// threshold are marked, with an italic line naming it: the loadout as the player chooses it, the
// one sent during a telling, none after a reload (the form is empty then, as the wait shows). It
// chooses nothing; the loadout's rite and custom are chosen on the Challenge spread.

import type { Piece } from '../api/types'
import { artOf, customArt, riteArt } from '../art'
import { Articles, type Entry } from '../book/Article'
import { Page, type Side } from '../book/Book'
import { Cartouche } from '../book/paper'
import type { PageArgs } from '../book/spread'
import { shelved } from './shelf'

interface Shelf {
  side: Side
  title: string
  pieces: Piece[]
  /** The ids of those the crew know. */
  known: string[]
  art: Readonly<Record<string, string>>
  /** The piece chosen for the coming threshold, if any. */
  chosen: string | null
  /** The coming threshold's challenge, for the chosen piece's line. */
  challenge: string
  problems?: string[]
}

function ShelfPage({ side, title, pieces, known, art, chosen, challenge, problems }: Shelf) {
  const start = side === 'l'
  const entries = shelved(pieces, known).map(({ piece, learned }): Entry => {
    const picked = piece.id === chosen
    return {
      id: piece.id,
      picture: artOf(art, piece.id),
      name: piece.name,
      words: piece.description,
      chosen: picked,
      meta: !learned ? 'Not yet learned' : picked ? `Chosen for ${challenge}` : undefined,
      subdued: !learned,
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
      title="Rites"
      pieces={data.catalogue.rites}
      known={data.run.rites}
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
      known={data.run.customs}
      art={customArt}
      chosen={data.form.custom}
      challenge={data.run.next.challenge.name}
      problems={data.problems}
    />
  )
}
