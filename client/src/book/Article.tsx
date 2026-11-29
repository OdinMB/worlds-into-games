// A reference entry, as the Items and Rites & Customs spreads show it: whole on a wide book, on a
// paper slip of its own (its picture, its name, an italic line on what it is chosen for, its
// words), and on a narrower one, the compact book among them, a chip with its picture and name,
// cue Read, that opens the same in a reading. Both forms are drawn and the book's container query
// shows one (ADR-0026, book.css's `whole-only` and `compact-only`); the hidden one is out of the
// accessibility tree. An entry chosen for the coming threshold is marked on both: its slip backed
// in terracotta, its chip carrying the picker's terracotta diamond. A mark attached to an entry
// (an item's carriers) is pinned over its slip's top right corner, where its pictures may be picks
// that open readings on the page's picker, and drawn beside its chip's name as pictures only;
// the words it stands for are on the slip for a screen reader, in the chip's name, and in the
// chip's reading. The entries are larger the fewer a page holds. The whole form, on slips of its
// caller's, also draws the Challenge spread's chosen rite and custom. Its styles:
// book/articles.css.

import './articles.css'

import type { ReactNode } from 'react'

import { Pick } from './controls'
import { Pic, Placard } from './paper'
import { usePicker, type OpenReading } from './usePicker'

export interface Entry {
  id: string
  /** The art's URL; the bundle glyph where there is none yet. */
  picture: string | undefined
  name: string
  /** An italic line under the name: what a rite or custom is chosen for. */
  meta?: string
  words: string
  /** Chosen for the coming threshold. */
  chosen?: boolean
  /** Who holds an item: the words a screen reader is given, and the mark drawn with the entry, or
   * null for none. The mark is drawn over the slip with the page's picker, its pictures may be
   * picks, and inside the chip with null, pictures only. */
  attached?: { words: string; mark: ((open: OpenReading | null) => ReactNode) | null }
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
  toggle: OpenReading
  rot: number
}

/** One entry both ways: whole on its slip, and as a chip that reads it. */
function Article({ entry, toggle, rot }: ArticleProps) {
  const chosen = entry.chosen ?? false
  const { attached } = entry
  const mark = attached?.mark ?? null
  return (
    <article className="article">
      <Placard className="art-slip whole-only" rot={rot} backed={chosen} back="var(--terra)">
        <ArticleWhole entry={entry} />
        {attached && <span className="vh">{attached.words}</span>}
      </Placard>
      {mark && <span className="art-att whole-only">{mark(toggle)}</span>}
      <Pick
        cue="Read"
        label={`${entry.name}${chosen ? ', chosen' : ''}${attached ? `, ${attached.words}` : ''}`}
        className="art-chip compact-only"
        rot={rot}
        onOpen={(anchor) =>
          toggle(anchor, {
            label: entry.name,
            body: (
              <>
                <ArticleWhole entry={entry} className="art-read" />
                {attached && <p className="art-held">{attached.words}</p>}
              </>
            ),
          })
        }
      >
        <Pic src={entry.picture} className="art-cpic" />
        <span className="tn">{entry.name}</span>
        {chosen && <i className="omark" aria-hidden="true" />}
        {mark && <span aria-hidden="true">{mark(null)}</span>}
      </Pick>
    </article>
  )
}

const ROT = [-0.6, 0.5, 0.4, -0.5]

/** A page's entries, with the one picker their readings open in: two columns, or one while the
 * page holds three or fewer, each the larger the fewer there are (`--n`, book/articles.css). */
export function Articles({ entries }: { entries: Entry[] }) {
  const { toggle, picker } = usePicker()
  return (
    <>
      <div className={`articles ${entries.length <= 3 ? 'few' : ''}`} style={{ '--n': entries.length }}>
        {entries.map((entry, i) => (
          <Article key={entry.id} entry={entry} toggle={toggle} rot={ROT[i % ROT.length]} />
        ))}
      </div>
      {picker}
    </>
  )
}
