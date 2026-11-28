// A reference entry, as the Items and Rites & Customs spreads show it: whole on a wide book, on a
// paper slip of its own (its picture, its name, an italic line on who holds it or what it is
// chosen for, its words), and on a narrower one, the compact book among them, a chip with its
// picture and name, cue Read, that opens the same in a reading. Both forms are drawn and the
// book's container query shows one (ADR-0026, book.css's `whole-only` and `compact-only`); the
// hidden one is out of the accessibility tree. An entry chosen for the coming threshold is marked
// on both: its slip backed in terracotta, its chip carrying the picker's terracotta diamond; a
// subdued one (a rite or custom not yet learned) is faded on both. The whole form alone, without a
// slip, also draws the Challenge spread's chosen rite and custom.

import { Pick } from './controls'
import { Pic, Placard } from './paper'
import { usePicker, type ReadingSpec } from './usePicker'

export interface Entry {
  id: string
  /** The art's URL; the bundle glyph where there is none yet. */
  picture: string | undefined
  name: string
  /** An italic line under the name: who holds an item, or what a rite or custom is chosen for. */
  meta?: string
  words: string
  /** Chosen for the coming threshold. */
  chosen?: boolean
  /** Drawn faded, slip and chip alike: a rite or custom the crew have not learned yet. */
  subdued?: boolean
}

/** An entry written out: its cut-out beside its name, the meta line, its words. */
export function ArticleWhole({ entry, className = '' }: { entry: Entry; className?: string }) {
  return (
    <div className={`art-whole ${className}`}>
      <Pic src={entry.picture} className="art-pic" />
      <h3 className="art-nm">{entry.name}</h3>
      {entry.meta !== undefined && <p className="art-meta">{entry.meta}</p>}
      <p className="art-words">{entry.words}</p>
    </div>
  )
}

interface ArticleProps {
  entry: Entry
  /** The page's picker, which opens the reading where the chip shows. */
  toggle: (anchor: HTMLElement, spec: ReadingSpec) => void
  rot: number
}

/** One entry both ways: whole on its slip, and as a chip that reads it. */
function Article({ entry, toggle, rot }: ArticleProps) {
  const chosen = entry.chosen ?? false
  const meta = entry.meta === undefined ? '' : `, ${entry.meta.toLowerCase()}`
  return (
    <article className={`article ${entry.subdued ? 'subdued' : ''}`}>
      <Placard className="art-slip whole-only" rot={rot} backed={chosen} back="var(--terra)">
        <ArticleWhole entry={entry} />
      </Placard>
      <Pick
        cue="Read"
        label={`${entry.name}${chosen ? ', chosen' : ''}${entry.subdued ? meta : ''}`}
        className="art-chip compact-only"
        rot={rot}
        onOpen={(anchor) =>
          toggle(anchor, { label: entry.name, body: <ArticleWhole entry={entry} className="art-read" /> })
        }
      >
        <Pic src={entry.picture} className="art-cpic" />
        <span className="tn">{entry.name}</span>
        {chosen && <i className="omark" aria-hidden="true" />}
      </Pick>
    </article>
  )
}

const ROT = [-0.6, 0.5, 0.4, -0.5]

/** A page's entries in two columns, with the one picker their readings open in. */
export function Articles({ entries }: { entries: Entry[] }) {
  const { toggle, picker } = usePicker()
  return (
    <>
      <div className="articles">
        {entries.map((entry, i) => (
          <Article key={entry.id} entry={entry} toggle={toggle} rot={ROT[i % ROT.length]} />
        ))}
      </div>
      {picker}
    </>
  )
}
