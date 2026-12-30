// The run's end, a spread of the book under its own tab. Left: which end it was (in Salt Caravan
// the city reached, or the road ending at a named threshold), then the crew in camp-line order, each
// with their figure and one fixed line (end/ending.ts has the sentences), and two tickets: Keep the
// story, which saves the run as one page (end/useKeepStory.ts) and says on a placard above the foot
// that it did, and Set out again, which opens the crew pick. Right: the road so far, one line per
// crossed threshold in road order with a sage diamond per gain and a terracotta cross per loss,
// nothing written out, each opening that threshold's episode again. No score, no grade. Its own
// styles: end/end.css.

import './end.css'

import type { HistoryEntry } from '../api/types'
import { Page } from '../book/Book'
import type { EndedBook } from '../book/bookData'
import { Ticket } from '../book/controls'
import { counted, names, ordinal } from '../book/names'
import { Cartouche, FigBox, Placard } from '../book/paper'
import { FIRST_STEP, toHash } from '../book/route'
import type { PageArgs } from '../book/spread'
import { words } from '../world/world'
import { crewLine, endLine, endTitle } from './ending'
import { useKeepStory } from './useKeepStory'

export function EndLeft({ data, actions }: PageArgs<EndedBook>) {
  const { run, catalogue } = data
  const named = names(catalogue)
  const { state, problems, keep } = useKeepStory(run)
  return (
    <Page
      side="l"
      view="end"
      problems={problems}
      back={
        <Ticket className="back" disabled={state === 'keeping'} onClick={keep}>
          {state === 'keeping' ? 'One moment…' : 'Keep the story'}
        </Ticket>
      }
      foot={<Ticket onClick={actions.beginAgain}>Set out again</Ticket>}
    >
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {endTitle(run)}
        </h2>
      </Cartouche>
      <Placard className="end-line">
        <p className="read dc">{endLine(run)}</p>
      </Placard>
      <ul className="roll">
        {run.crew.map((member) => (
          <li key={member.member} className={member.status === 'lost' ? 'stayed' : undefined}>
            <FigBox member={member.member} className="bust" />
            <span className="read-s">{crewLine(member, run, named)}</span>
          </li>
        ))}
      </ul>
      {/* always there, so that a screen reader hears what comes into it */}
      <div className="kept" role="status">
        {state === 'kept' && (
          <Placard rot={0.6}>
            <p className="read-s">{words.kept}</p>
          </Placard>
        )}
      </div>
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

export function EndRight({ data }: PageArgs<EndedBook>) {
  const { history } = data.run
  return (
    <Page side="r" view="end">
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
