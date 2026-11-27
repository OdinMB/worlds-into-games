// The run's end, a spread of the book under its own tab. Left: which end it was (the city
// reached, or the road ending at a named threshold), then the crew in camp-line order, each with
// their figure and one fixed line: walking in at the gates, still walking, or staying behind at a
// threshold (never a death), and Set out again, which opens the crew pick. Right: the road so
// far, one line per crossed threshold in road order with a sage diamond per gain and a
// terracotta cross per loss, nothing written out, each opening that threshold's episode again.
// No score, no grade.

import type { HistoryEntry, Member } from '../api/types'
import type { EndedBook, EndedRun } from '../api/useRun'
import { crewArt } from '../art'
import { Page } from '../book/Book'
import { Ticket } from '../book/controls'
import { counted, names, ordinal, type Names } from '../book/names'
import { Cartouche, FigBox, Placard } from '../book/paper'
import { FIRST_STEP, toHash } from '../book/route'
import type { PageArgs } from '../book/spread'

function thresholdName(history: HistoryEntry[], index: number | null): string {
  return history.find((entry) => entry.index === index)?.name ?? 'the last threshold'
}

function endLine(run: EndedRun): string {
  if (run.end.reason === 'arrived') return 'The caravan reaches the city before the gates close.'
  return `Too few can walk on. The road ends at ${thresholdName(run.history, run.end.at)}.`
}

function crewLine(member: Member, arrived: boolean, history: HistoryEntry[], named: Names): string {
  const name = named.crew(member.member)
  if (member.status === 'lost') return `${name} stayed behind at ${thresholdName(history, member.lost_at)}.`
  return arrived ? `${name} walks in at the gates.` : `${name} still walks.`
}

export function EndLeft({ data, actions, folio }: PageArgs<EndedBook>) {
  const { run, catalogue } = data
  const named = names(catalogue)
  const arrived = run.end.reason === 'arrived'
  return (
    <Page
      side="l"
      view="end"
      head="The Salt Caravan"
      folio={folio}
      foot={<Ticket onClick={actions.beginAgain}>Set out again</Ticket>}
    >
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {arrived ? 'The City' : 'The Road Ends'}
        </h2>
      </Cartouche>
      <Placard className="end-line">
        <p className="read dc">{endLine(run)}</p>
      </Placard>
      <ul className="roll">
        {run.crew.map((member) => (
          <li key={member.member} className={member.status === 'lost' ? 'stayed' : undefined}>
            <FigBox src={crewArt[member.member]} alt="" className="bust" />
            <span className="read-s">{crewLine(member, arrived, run.history, named)}</span>
          </li>
        ))}
      </ul>
    </Page>
  )
}

const ROAD_ROT = [-0.7, 0.5, -0.3, 0.8]

/** A crossing's line on the road, for the ear: its place, its name, and how much it gave and took. */
function roadLabel(entry: HistoryEntry): string {
  const tally = [
    counted(entry.gained.length, 'gain', 'gains') ?? 'no gain',
    counted(entry.lost.length, 'loss', 'losses') ?? 'no loss',
  ]
  return `Read it again: the ${ordinal(entry.index + 1).toLowerCase()} threshold, ${entry.name}, ${tally.join(', ')}`
}

export function EndRight({ data, folio }: PageArgs<EndedBook>) {
  const { history } = data.run
  return (
    <Page side="r" view="end" head="The Road So Far" folio={folio + 1}>
      <ol className="road">
        {history.map((entry, i) => (
          <li key={entry.index}>
            <a
              className="pick road-pick"
              href={toHash({ kind: 'past', crossing: entry.index + 1, part: FIRST_STEP })}
              data-cue="Read it again"
              aria-label={roadLabel(entry)}
              style={{ '--rot': `${ROAD_ROT[i % ROAD_ROT.length]}deg` }}
            >
              <span className="chip">
                <span className="pp">
                  <span className="ord">{ordinal(entry.index + 1)}</span>
                  <span className="nm">{entry.name}</span>
                  <span className="marks" aria-hidden="true">
                    {entry.gained.map((line, k) => (
                      <i key={`g${k}:${line}`} className="mk g" />
                    ))}
                    {entry.lost.map((line, k) => (
                      <i key={`x${k}:${line}`} className="mk x" />
                    ))}
                  </span>
                </span>
                <i className="pin" aria-hidden="true" />
                <i className="chev" aria-hidden="true" />
              </span>
            </a>
          </li>
        ))}
      </ol>
    </Page>
  )
}
