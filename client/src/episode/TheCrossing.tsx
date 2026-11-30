// *The crossing* at the top of the told page's right page, above what the crew said (the epilogue
// keeps the left page with the challenge's plate): every Gained and Lost of the threshold's
// steps in order, each with whom it fell on, what was given up and who stayed behind
// (episode/crossing.ts), drawn as History draws an entry's lines. Whole on its placard on a book
// wider than the compact one, and on a compact one a Read chip that opens it in a reading
// (ADR-0026). It tells nothing the steps did not: what was hidden at the threshold stays hidden
// (ADR-0036).

import type { Challenge } from '../api/types'
import { ReadingChip } from '../book/controls'
import { speaksOf, type Names } from '../book/names'
import { Placard } from '../book/paper'
import type { Toggle } from '../book/usePicker'
import { crossingCount, type Crossing } from './crossing'

const TITLE = 'The crossing'

function Lines({ crossing, challenge, named }: { crossing: Crossing; challenge: Challenge; named: Names }) {
  const nothing =
    crossing.lines.length === 0 && crossing.spent.length === 0 && crossing.stayedBehind.length === 0
  return (
    <>
      {crossing.lines.map((line, i) => {
        const whom = line.target === null ? null : speaksOf(line.target, challenge, named)
        return (
          <p key={i} className={`read-s gl ${line.kind === 'gained' ? 'g' : 'x'}`}>
            <span className={`lab ${line.kind === 'gained' ? 'gain' : 'loss'}`}>
              {line.kind === 'gained' ? 'Gained:' : 'Lost:'}
            </span>{' '}
            {line.name}
            {whom && ` (${whom})`}
          </p>
        )
      })}
      {crossing.spent.length > 0 && (
        <p className="read-s gl x">
          <span className="lab loss">Given up:</span> {crossing.spent.join(', ')}
        </p>
      )}
      {crossing.stayedBehind.map((member) => (
        <p key={member} className="read-s gl x">
          {named.crew(member)} stayed behind.
        </p>
      ))}
      {nothing && <p className="read-s crossing-none">Nothing was gained or lost.</p>}
    </>
  )
}

export function TheCrossing({
  crossing,
  challenge,
  named,
  toggle,
}: {
  crossing: Crossing
  challenge: Challenge
  named: Names
  /** The page's picker, which opens the reading on a compact book. */
  toggle: Toggle
}) {
  return (
    <>
      <Placard className="crossing whole-only">
        <div className="lab">{TITLE}</div>
        <Lines crossing={crossing} challenge={challenge} named={named} />
      </Placard>
      <ReadingChip
        title={TITLE}
        line={crossingCount(crossing)}
        rot={0.7}
        className="compact-only crossing-pick"
        onOpen={(anchor) =>
          toggle(anchor, {
            label: TITLE,
            body: (
              <div className="crossing">
                <div className="pk-h">
                  <span className="lab">{TITLE}</span>
                </div>
                <Lines crossing={crossing} challenge={challenge} named={named} />
              </div>
            ),
          })
        }
      />
    </>
  )
}
