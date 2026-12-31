// *The crossing* at the top of the told page's right page, above what the crew said (the epilogue
// keeps the left page with the challenge's plate): every Gained and Lost of the threshold's
// steps in order, each with whom it fell on, what was given up and who stayed behind
// (episode/crossing.ts), drawn as History draws an entry's lines. Whole on its placard on a book
// wider than the compact one, and on a compact one a Read chip that opens it in a reading
// (ADR-0026). It tells nothing the steps did not: what was hidden at the threshold stays hidden
// (ADR-0036).

import type { Challenge } from '../api/types'
import { consequenceLabel, GIVEN_UP, speaksOf, stayedBehind, type Names } from '../book/names'
import { QUIET } from '../book/paper'
import type { Toggle } from '../book/usePicker'
import { WholeOrRead } from '../book/WholeOrRead'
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
              {consequenceLabel(line.kind)}
            </span>{' '}
            {line.name}
            {whom && ` (${whom})`}
          </p>
        )
      })}
      {crossing.spent.length > 0 && (
        <p className="read-s gl x">
          <span className="lab loss">{GIVEN_UP}</span> {crossing.spent.join(', ')}
        </p>
      )}
      {crossing.stayedBehind.map((member) => (
        <p key={member} className="read-s gl x">
          {stayedBehind(named.crew(member))}
        </p>
      ))}
      {nothing && <p className="read-s crossing-none">{QUIET}</p>}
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
  const lines = <Lines crossing={crossing} challenge={challenge} named={named} />
  return (
    <WholeOrRead
      title={TITLE}
      line={crossingCount(crossing)}
      rot={0.7}
      open={toggle}
      whole={
        <>
          <div className="lab">{TITLE}</div>
          {lines}
        </>
      }
      read={
        <div className="crossing">
          <div className="pk-h">
            <span className="lab">{TITLE}</span>
          </div>
          {lines}
        </div>
      }
      wholeClass="crossing"
      chipClass="crossing-pick"
    />
  )
}
