// The Items spread: what the caravan can use, the items a walking member carries or that lie
// spare, in the catalogue's order, half on each page, each with its picture and its description
// (book/Article.tsx), whole on a paper slip on a wide book, a chip that reads it on a narrower
// one, and who in this run carries it as a mark of pictures (items/Carriers.tsx): its carriers'
// busts, pinned over the slip's corner, each naming them on hover and focus and opening their
// reading on press, and beside the chip's name; a spare copy draws nothing, and a screen reader
// and the chip's reading get carriers and spares in words. With nothing at all, the left page
// says so. It changes nothing; items change hands on the Challenge and Crew spreads.

import type { Piece, RunView } from '../api/types'
import { Articles, type Entry } from '../book/Article'
import { Page, type Side } from '../book/Book'
import { names } from '../book/names'
import { Cartouche } from '../book/paper'
import type { PageArgs } from '../book/spread'
import type { OpenReading } from '../book/usePicker'
import { words } from '../world/world'
import { Carriers } from './Carriers'
import { holdersOf, holdingLine, type Holders } from './holding'

/** The catalogue's items the caravan holds, each with who holds it: carried by someone walking,
 * or spare. */
function held(run: RunView, items: Piece[]): { item: Piece; holders: Holders }[] {
  return items
    .map((item) => ({ item, holders: holdersOf(run, item.id) }))
    .filter(({ holders }) => holders.carriers.length > 0 || holders.spares > 0)
}

/** The items a page holds: the first half on the left, the rest on the right. */
function onPage<T>(items: T[], side: Side): T[] {
  const half = Math.ceil(items.length / 2)
  return side === 'l' ? items.slice(0, half) : items.slice(half)
}

function ItemsPage({ data, side }: PageArgs & { side: Side }) {
  const { run, catalogue } = data
  const named = names(catalogue)
  const items = held(run, catalogue.items)
  const entries = onPage(items, side).map(({ item, holders }): Entry => ({
    id: item.id,
    picture: { kind: 'item', id: item.id },
    name: item.name,
    words: item.description,
    attached: {
      words: holdingLine(holders, named),
      mark:
        holders.carriers.length === 0
          ? null
          : (open: OpenReading | null) => <Carriers holders={holders} item={item.name} named={named} open={open} />,
    },
  }))
  return (
    <Page side={side} view="items" problems={side === 'r' ? data.problems : undefined}>
      {side === 'l' && (
        <Cartouche>
          <h2 className="title" tabIndex={-1} data-start>
            {words.carries}
          </h2>
        </Cartouche>
      )}
      {side === 'l' && items.length === 0 && <p className="none-held">{words.carries_nothing}</p>}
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
