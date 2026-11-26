// The History: one crossed threshold to a page, two to a spread, newest first. Each page holds
// the crossing's Gained and Lost lines, what was given up, who stayed behind, and the night's
// jobs and clues before it. Earlier turns back to the two before; Later forward again. Before
// any crossing, one placard says so. The run end lists its road with the same entry.

import type { ReactNode } from 'react'

import type { Catalogue, HistoryEntry } from '../api/types'
import { pictureArt, uiArt } from '../art'
import { Page, type Side } from '../book/Book'
import { Ticket } from '../book/controls'
import { names, ordinal, type Names } from '../book/names'
import { Cut, Placard } from '../book/paper'
import { toHash } from '../book/route'
import type { PageArgs } from '../book/spread'
import { JobLine } from '../camp/JobLine'
import { historyPages } from './pages'

/** One crossing, as the History and the run end show it. */
export function Entry({
  entry,
  catalogue,
  named,
  side = 'l',
  start = false,
  compact = false,
}: {
  entry: HistoryEntry
  catalogue: Catalogue
  named: Names
  side?: Side
  /** The page's heading, where focus lands after a turn. */
  start?: boolean
  /** Without the night before it, as the run end lists the road. */
  compact?: boolean
}) {
  return (
    <Placard className="entry" backed back={side === 'r' ? 'var(--terra)' : undefined}>
      <h2 className="name" tabIndex={start ? -1 : undefined} data-start={start || undefined}>
        {entry.name}
      </h2>
      <p className="who">{ordinal(entry.index + 1).toLowerCase()} threshold</p>
      {entry.gained.map((line) => (
        <p key={`gained:${line}`} className="read-s gl g">
          <span className="lab gain">Gained:</span> {line}
        </p>
      ))}
      {entry.lost.map((line) => (
        <p key={`lost:${line}`} className="read-s gl x">
          <span className="lab loss">Lost:</span> {line}
        </p>
      ))}
      {entry.spent.length > 0 && (
        <p className="read-s gl x">
          <span className="lab loss">Given up:</span> {entry.spent.join(', ')}
        </p>
      )}
      {entry.stayed_behind.map((member) => (
        <p key={member} className="read-s gl x">
          {named.crew(member)} stayed behind.
        </p>
      ))}
      {!compact && (entry.jobs.length > 0 || entry.clues.length > 0) && (
        <ul className="nightof read-s">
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
      )}
    </Placard>
  )
}

function HistoryPage({
  side,
  entry,
  catalogue,
  folio,
  foot,
  back,
  empty,
}: {
  side: Side
  entry: HistoryEntry | null
  catalogue: Catalogue
  folio: number
  foot?: ReactNode
  back?: ReactNode
  empty: boolean
}) {
  const picture = entry?.picture ? pictureArt(entry.picture) : undefined
  return (
    <Page side={side} view="history" head="The Road So Far" folio={folio} foot={foot} back={back}>
      {entry !== null ? (
        <>
          <Entry
            entry={entry}
            catalogue={catalogue}
            named={names(catalogue)}
            side={side}
            start={side === 'l'}
          />
          <div className="h-pic">{picture && <Cut src={picture} />}</div>
        </>
      ) : empty ? (
        <>
          <Placard className="entry" backed>
            <h2 className="name" tabIndex={-1} data-start>
              No threshold crossed yet.
            </h2>
          </Placard>
          <div className="h-pic">
            <Cut src={uiArt.friezeCaravan} alt="The salt caravan on the road, camels in single file" />
          </div>
        </>
      ) : null}
    </Page>
  )
}

export function HistoryLeft({ data, folio, page }: PageArgs & { page: number }) {
  const spreads = historyPages(data.run.history)
  const spread = spreads[page - 1]
  const earlier = page < spreads.length
  return (
    <HistoryPage
      side="l"
      entry={spread?.left ?? null}
      catalogue={data.catalogue}
      folio={folio}
      empty={spread === undefined}
      back={
        earlier ? (
          <Ticket className="back" href={toHash({ kind: 'history', page: page + 1 })}>
            Earlier
          </Ticket>
        ) : undefined
      }
    />
  )
}

export function HistoryRight({ data, folio, page }: PageArgs & { page: number }) {
  const spread = historyPages(data.run.history)[page - 1]
  return (
    <HistoryPage
      side="r"
      entry={spread?.right ?? null}
      catalogue={data.catalogue}
      folio={folio + 1}
      empty={false}
      foot={
        page > 1 ? (
          <Ticket href={toHash({ kind: 'history', page: page - 1 })}>Later</Ticket>
        ) : undefined
      }
    />
  )
}
