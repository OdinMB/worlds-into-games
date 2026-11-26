// The end of a run, in the book's shell with no tabs: which end it was, who still walks, who
// stayed behind and where, and the road in the History's entries; no score. Its own spread is
// milestone 4's.

import type { Catalogue, RunView } from '../api/types'
import { Book, Page } from '../book/Book'
import { Ticket } from '../book/controls'
import { names } from '../book/names'
import { Cartouche, Placard } from '../book/paper'
import { folio } from '../book/route'
import { walking } from '../camp/night'
import { Entry } from '../history/HistorySpread'

export function RunEndPage({
  run,
  catalogue,
  onAgain,
}: {
  run: RunView
  catalogue: Catalogue
  onAgain: () => void
}) {
  const named = names(catalogue)
  const thresholdName = (index: number | null) =>
    run.history.find((entry) => entry.index === index)?.name ?? 'the last threshold'
  const stayed = run.crew.filter((member) => member.status === 'lost')
  const arrived = run.end?.reason === 'arrived'
  const number = folio({ kind: 'camp' }, run)

  return (
    <Book>
      <div className="pages">
        <Page side="l" view="end" head="The Salt Caravan" folio={number}>
          <Cartouche>
            <h2 className="title" tabIndex={-1} data-start>
              {arrived ? 'The City' : 'The Road Ends'}
            </h2>
          </Cartouche>
          <Placard className="end-line">
            <p className="read dc">
              {arrived
                ? 'The caravan reaches the city before the gates close.'
                : `Too few can walk on. The road ends at ${thresholdName(run.end?.at ?? null)}.`}
            </p>
          </Placard>
          <div className="lab sec" style={{ marginTop: 'calc(var(--bh) * 1.6)' }}>
            Still walking
          </div>
          <ul className="roll read-s">
            {walking(run).map((member) => (
              <li key={member.member}>{named.crew(member.member)}</li>
            ))}
            {stayed.map((member) => (
              <li key={member.member}>
                <em>
                  {named.crew(member.member)} stayed behind at {thresholdName(member.lost_at)}
                </em>
              </li>
            ))}
          </ul>
          <div className="again">
            <Ticket onClick={onAgain}>Set out again</Ticket>
          </div>
        </Page>
        <Page side="r" view="end" head="The Road So Far" folio={number + 1}>
          <div className="fit">
            <ul className="road">
              {run.history.map((entry) => (
                <li key={entry.index}>
                  <Entry entry={entry} catalogue={catalogue} named={named} side="r" compact />
                </li>
              ))}
            </ul>
          </div>
        </Page>
      </div>
    </Book>
  )
}
