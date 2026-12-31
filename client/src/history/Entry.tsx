// One crossing as the History draws it: its name and which threshold it was, its Gained and Lost
// lines, what was given up, who stayed behind, and the visit to the resting place before it, where
// one stood and took an action: the place's name on a dashed rule, then each action taken
// (rest/RestLine.tsx). A busy entry (busy.ts) is drawn two ways, and the book's container query
// shows one (ADR-0026): whole on a wide book, and on a compact one its headline, the Gained and
// Lost lines cut to one line each and who stayed behind (folded into the chip's count where the
// headline would outgrow its room), with a Read chip that opens it whole in a reading.

import type { HistoryEntry, RestVisit } from '../api/types'
import type { Side } from '../book/Book'
import { ReadingChip } from '../book/controls'
import { consequenceLabel, GIVEN_UP, ordinal, stayedBehind, type Names } from '../book/names'
import { Placard } from '../book/paper'
import type { ReadingSpec } from '../book/usePicker'
import { RestLine } from '../rest/RestLine'
import { foldsStayedBehind, leftOut } from './busy'

interface Crossing {
  entry: HistoryEntry
  named: Names
}

/** The visit before the crossing, where it took an action; null where there was none. */
const visitOf = (entry: HistoryEntry): RestVisit | null =>
  entry.rest !== null && entry.rest.taken.length > 0 ? entry.rest : null

/** Gained, Lost, Given up and who stayed behind; on a busy entry's compact page Gained and Lost
 * keep one line each (`cq`), Given up waits for the reading, and so does who stayed behind where
 * the headline would outgrow its room (`foldsStayedBehind`; the chip counts them). */
function Outcome({ entry, named, busy }: { entry: HistoryEntry; named: Names; busy: boolean }) {
  return (
    <>
      {entry.gained.map((line) => (
        <p key={`gained:${line}`} className="read-s gl g cq">
          <span className="lab gain">{consequenceLabel('gained')}</span> {line}
        </p>
      ))}
      {entry.lost.map((line) => (
        <p key={`lost:${line}`} className="read-s gl x cq">
          <span className="lab loss">{consequenceLabel('lost')}</span> {line}
        </p>
      ))}
      {entry.spent.length > 0 && (
        <p className={`read-s gl x ${busy ? 'whole-only' : ''}`}>
          <span className="lab loss">{GIVEN_UP}</span> {entry.spent.join(', ')}
        </p>
      )}
      {entry.stayed_behind.map((member) => (
        <p key={member} className={`read-s gl x ${busy && foldsStayedBehind(entry) ? 'whole-only' : ''}`}>
          {stayedBehind(named.crew(member))}
        </p>
      ))}
    </>
  )
}

/** The visit to the resting place before a crossing: its name on the rule, then each action
 * taken, in order. */
function Visit({ visit, named, className }: { visit: RestVisit; named: Names; className: string }) {
  return (
    <div className={`restof ${className}`}>
      <p className="rest-at">
        <span className="lab">{visit.name}</span>
      </p>
      <ul>
        {visit.taken.map((line) => (
          <li key={line.action}>
            <RestLine line={line} named={named} />
          </li>
        ))}
      </ul>
    </div>
  )
}

/** The crossing's placard on its page. */
export function Entry({
  entry,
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
  const visit = visitOf(entry)
  return (
    <Placard className={`entry ${busy ? 'busy' : ''}`} backed back={side === 'r' ? 'var(--terra)' : undefined}>
      <h2 className="name" tabIndex={start ? -1 : undefined} data-start={start || undefined}>
        {entry.name}
      </h2>
      <p className="who">{ordinal(entry.index + 1).toLowerCase()} threshold</p>
      <Outcome entry={entry} named={named} busy={busy} />
      {visit && <Visit visit={visit} named={named} className={`read-s ${busy ? 'whole-only' : ''}`} />}
    </Placard>
  )
}

const WHOLE = 'The whole crossing'

/** A busy entry's chip on a compact page, which opens the crossing whole in a reading. */
export function CrossingChip({
  entry,
  named,
  side,
  toggle,
}: Crossing & {
  side: Side
  /** The page's picker. */
  toggle: (anchor: HTMLElement, spec: ReadingSpec) => void
}) {
  const visit = visitOf(entry)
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
              {visit && <Visit visit={visit} named={named} className="read-s" />}
            </div>
          ),
        })
      }
    />
  )
}
