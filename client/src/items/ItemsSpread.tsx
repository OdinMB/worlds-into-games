// The Items spread: every item the catalogue holds, in its order, half on each page, each with
// its picture, who in this run holds it, and its description (book/Article.tsx): whole on a wide
// book, a chip that reads it on a narrower one. It changes nothing; items change hands on the
// Challenge and crew spreads.

import type { Piece } from '../api/types'
import { artOf, itemArt } from '../art'
import { Articles } from '../book/Article'
import { Page, type Side } from '../book/Book'
import { names } from '../book/names'
import { Cartouche } from '../book/paper'
import type { PageArgs } from '../book/spread'
import { holdersOf, holdingLine } from './holding'

/** The items a page holds: the first half on the left, the rest on the right. */
function onPage(items: Piece[], side: Side): Piece[] {
  const half = Math.ceil(items.length / 2)
  return side === 'l' ? items.slice(0, half) : items.slice(half)
}

function ItemsPage({ data, side }: PageArgs & { side: Side }) {
  const { run, catalogue } = data
  const named = names(catalogue)
  const entries = onPage(catalogue.items, side).map((item) => ({
    id: item.id,
    picture: artOf(itemArt, item.id),
    name: item.name,
    meta: holdingLine(holdersOf(run, item.id), named),
    words: item.description,
  }))
  return (
    <Page side={side} view="items" problems={side === 'r' ? data.problems : undefined}>
      {side === 'l' && (
        <Cartouche>
          <h2 className="title" tabIndex={-1} data-start>
            What the Caravan Carries
          </h2>
        </Cartouche>
      )}
      <Articles entries={entries} />
    </Page>
  )
}

export function ItemsLeft(args: PageArgs) {
  return <ItemsPage {...args} side="l" />
}

export function ItemsRight(args: PageArgs) {
  return <ItemsPage {...args} side="r" />
}
