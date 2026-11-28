// One crossing as the History draws it: its name and which threshold it was, its Gained and Lost
// lines, what was given up, who stayed behind, and the night before it (the jobs and the clue
// heard). A busy entry (busy.ts) is drawn two ways, and the book's container query shows one
// (ADR-0026): whole on a wide book, and on a compact one its headline, the Gained and Lost lines
// cut to one line each and who stayed behind, with a Read chip that opens it whole in a reading.

import type { Catalogue, HistoryEntry } from '../api/types'
import type { Side } from '../book/Book'
import { ReadingChip } from '../book/controls'
import { ordinal, type Names } from '../book/names'
import { Placard } from '../book/paper'
import type { ReadingSpec } from '../book/usePicker'
import { JobLine } from '../camp/JobLine'
import { leftOut } from './busy'

interface Crossing {
  entry: HistoryEntry
  catalogue: Catalogue
  named: Names
}

const hasNight = (entry: HistoryEntry) => entry.jobs.length + entry.clues.length > 0

/** Gained, Lost, Given up and who stayed behind; on a busy entry's compact page Gained and Lost
 * keep one line each (`cq`) and Given up waits for the reading. */
function Outcome({ entry, named, busy }: { entry: HistoryEntry; named: Names; busy: boolean }) {
  return (
    <>
      {entry.gained.map((line) => (
        <p key={`gained:${line}`} className="read-s gl g cq">
          <span className="lab gain">Gained:</span> {line}
        </p>
      ))}
      {entry.lost.map((line) => (
        <p key={`lost:${line}`} className="read-s gl x cq">
          <span className="lab loss">Lost:</span> {line}
        </p>
      ))}
      {entry.spent.length > 0 && (
        <p className={`read-s gl x ${busy ? 'whole-only' : ''}`}>
          <span className="lab loss">Given up:</span> {entry.spent.join(', ')}
        </p>
      )}
      {entry.stayed_behind.map((member) => (
        <p key={member} className="read-s gl x">
          {named.crew(member)} stayed behind.
        </p>
      ))}
    </>
  )
}

/** The night before a crossing: its jobs, then the clue heard. */
function Night({ entry, catalogue, named, className }: Crossing & { className: string }) {
  return (
    <ul className={className}>
      {entry.jobs.map((job) => (
        <li key={job.member}>
          <JobLine job={job} catalogue={catalogue} />
        </li>
      ))}
      {entry.clues.map((clue) => (
        <li key={clue.wording}>
          {named.crew(clue.member)} remembered: “{clue.wording}”
        </li>
      ))}
    </ul>
  )
}

/** The crossing's placard on its page. */
export function Entry({
  entry,
  catalogue,
  named,
  side,
  start,
  busy,
}: Crossing & {
  side: Side
  /** The page's heading, where focus lands after a turn. */
  start: boolean
  busy: boolean
}) {
  return (
    <Placard className={`entry ${busy ? 'busy' : ''}`} backed back={side === 'r' ? 'var(--terra)' : undefined}>
      <h2 className="name" tabIndex={start ? -1 : undefined} data-start={start || undefined}>
        {entry.name}
      </h2>
      <p className="who">{ordinal(entry.index + 1).toLowerCase()} threshold</p>
      <Outcome entry={entry} named={named} busy={busy} />
      {hasNight(entry) && (
        <Night
          entry={entry}
          catalogue={catalogue}
          named={named}
          className={`nightof read-s ${busy ? 'whole-only' : ''}`}
        />
      )}
    </Placard>
  )
}

const WHOLE = 'The whole crossing'

/** A busy entry's chip on a compact page, which opens the crossing whole in a reading. */
export function CrossingChip({
  entry,
  catalogue,
  named,
  side,
  toggle,
}: Crossing & {
  side: Side
  /** The page's picker. */
  toggle: (anchor: HTMLElement, spec: ReadingSpec) => void
}) {
  return (
    <ReadingChip
      title={WHOLE}
      line={leftOut(entry)}
      rot={side === 'l' ? -0.7 : 0.6}
      className="entry-more compact-only"
      onOpen={(anchor) =>
        toggle(anchor, {
          label: entry.name,
          body: (
            <div className="entry-read">
              <div className="pk-h">
                <span className="lab">{entry.name}</span>
              </div>
              <Outcome entry={entry} named={named} busy={false} />
              {hasNight(entry) && (
                <Night entry={entry} catalogue={catalogue} named={named} className="nightof read-s" />
              )}
            </div>
          ),
        })
      }
    />
  )
}
