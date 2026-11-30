// A part drawn both ways (ADR-0026): written out on its placard on a wide book, and on a compact
// one a Read chip, with a count or a hint for its line, that opens the same words in a reading.
// Where the switch falls is the page's (book.css's `whole-only` and `compact-only`): 860px on most
// pages, 1100px on Items, Rites & Customs, the Crew, Resting place and Challenge spreads
// (ADR-0030).

import type { ReactNode } from 'react'

import { ReadingChip } from './controls'
import { Placard } from './paper'
import type { OpenReading } from './usePicker'

export function WholeOrRead({
  title,
  line,
  rot,
  open,
  whole,
  read = whole,
  wholeClass,
  chipClass = '',
  row = false,
}: {
  /** The chip's title and the reading's label. */
  title: string
  /** The chip's line under its title. */
  line: string
  rot?: number
  /** The page's picker, which opens the reading. */
  open: OpenReading
  /** What the placard holds on a wide book. */
  whole: ReactNode
  /** What the reading holds; the placard's words where it is not given. */
  read?: ReactNode
  /** The placard's own class. */
  wholeClass: string
  /** The chip's own class. */
  chipClass?: string
  /** Whether the chip stands in an action row of its own. */
  row?: boolean
}) {
  const chip = (
    <ReadingChip
      title={title}
      line={line}
      rot={rot}
      className={row ? chipClass : `compact-only ${chipClass}`}
      onOpen={(anchor) => open(anchor, { label: title, body: read })}
    />
  )
  return (
    <>
      <Placard className={`${wholeClass} whole-only`}>{whole}</Placard>
      {row ? <div className="act-row compact-only">{chip}</div> : chip}
    </>
  )
}
