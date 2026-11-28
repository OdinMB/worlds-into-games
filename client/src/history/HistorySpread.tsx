// The History: one crossed threshold to a page, two to a spread, newest first. Each page holds
// the crossing's Gained and Lost lines, what was given up, who stayed behind, and the night's
// jobs and clues before it, with Read it again under it, which opens that threshold's episode
// again. Earlier turns back to the two before; Later forward again. Before any crossing, one
// placard says so. While the run is open the road band runs across the foot of both pages, above
// their tickets, and the newest spread's right foot offers to begin a new run; an ended run's road
// is on the run end.

import type { ReactNode } from 'react'

import type { Catalogue, HistoryEntry, RunView } from '../api/types'
import { isOpen, type BookData } from '../api/useRun'
import { pictureArt, uiArt } from '../art'
import { Page, type Side } from '../book/Book'
import { Ticket } from '../book/controls'
import { names, ordinal, type Names } from '../book/names'
import { Cut, Placard } from '../book/paper'
import { RoadBand } from '../book/RoadBand'
import { FIRST_STEP, toHash } from '../book/route'
import { reading, type PageArgs } from '../book/spread'
import { JobLine } from '../camp/JobLine'
import { BeginAnew } from './BeginAnew'
import { historyPages } from './pages'

/** One crossing, as the History shows it. */
function Entry({
  entry,
  catalogue,
  named,
  side,
  start,
}: {
  entry: HistoryEntry
  catalogue: Catalogue
  named: Names
  side: Side
  /** The page's heading, where focus lands after a turn. */
  start: boolean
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
      {(entry.jobs.length > 0 || entry.clues.length > 0) && (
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
  road,
  foot,
  back,
  problems,
  empty,
}: {
  side: Side
  entry: HistoryEntry | null
  catalogue: Catalogue
  /** The run whose road the band draws, while it is open; null once it has ended. */
  road: RunView | null
  foot?: ReactNode
  back?: ReactNode
  problems?: string[]
  empty: boolean
}) {
  const picture = entry?.picture ? pictureArt(entry.picture) : undefined
  return (
    <Page side={side} view="history" foot={foot} back={back} problems={problems}>
      {entry !== null ? (
        <>
          <Entry
            entry={entry}
            catalogue={catalogue}
            named={names(catalogue)}
            side={side}
            start={side === 'l'}
          />
          <div className="reread">
            <Ticket href={toHash({ kind: 'past', crossing: entry.index + 1, part: FIRST_STEP })}>
              Read it again
            </Ticket>
          </div>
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
      {road !== null && (
        <>
          <div className="band-space" />
          <RoadBand run={road} side={side} />
        </>
      )}
    </Page>
  )
}

/** The run whose road the History draws, while it is on the road. */
function roadOf(data: BookData): RunView | null {
  return isOpen(data.run) ? data.run : null
}

export function HistoryLeft({ data, page }: PageArgs<BookData> & { page: number }) {
  const spreads = historyPages(data.run.history)
  const spread = spreads[page - 1]
  const earlier = page < spreads.length
  return (
    <HistoryPage
      side="l"
      entry={spread?.left ?? null}
      catalogue={data.catalogue}
      road={roadOf(data)}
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

export function HistoryRight({ data, actions, page }: PageArgs<BookData> & { page: number }) {
  const spread = historyPages(data.run.history)[page - 1]
  const foot =
    page > 1 ? (
      <Ticket href={toHash({ kind: 'history', page: page - 1 })}>Later</Ticket>
    ) : isOpen(data.run) ? (
      <BeginAnew
        disabled={reading(data) || data.busy}
        onEnd={() => void actions.beginAnew()}
      />
    ) : undefined
  return (
    <HistoryPage
      side="r"
      entry={spread?.right ?? null}
      catalogue={data.catalogue}
      road={roadOf(data)}
      empty={false}
      foot={foot}
      problems={data.problems}
    />
  )
}
