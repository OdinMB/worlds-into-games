// What the crew know of the threshold ahead, on the Challenge spread's left page under its
// opening: what is at stake, its signs, the hour and weather it is crossed in, the rumours heard
// on the road, then what recon turned up (rest/ReconFinds.tsx): the parts turned face-up and the
// clues heard at resting places, each with where. Drawn both ways (ADR-0026): written out on its
// placard on a book wider than 1100px, smaller where recon found much (book/useFit.ts), and on a narrower one a Read chip, with the count line of
// known.ts, that opens it in a reading.

import type { ThresholdView } from '../api/types'
import { useFit } from '../book/useFit'
import type { Toggle } from '../book/usePicker'
import { WholeOrRead } from '../book/WholeOrRead'
import { ReconFinds } from '../rest/ReconFinds'
import { knownCount } from './known'

const KNOWN = 'What the crew know'

/** The list itself, under its heading, the same on the page and in the reading. */
function KnownList({ threshold }: { threshold: ThresholdView }) {
  const { challenge } = threshold
  const fitted = useFit<HTMLUListElement>('.ch-known')
  return (
    <>
      <div className="pk-h">
        <span className="lab">{KNOWN}</span>
      </div>
      <ul className="known" ref={fitted}>
        <li>
          <em>{challenge.stakes}</em>
        </li>
        {challenge.signs.map((sign) => (
          <li key={sign}>{sign}</li>
        ))}
        {threshold.conditions.map((condition) => (
          <li key={condition.id}>
            <span className="lab">{condition.name}:</span> {condition.description}
          </li>
        ))}
        {threshold.rumours.map((rumour) => (
          <li key={rumour}>
            <span className="lab">Rumour:</span> <em>{rumour}</em>
          </li>
        ))}
        <ReconFinds finds={threshold} />
      </ul>
    </>
  )
}

/** What the crew know both ways: whole on its placard, and the chip that reads it. */
export function WhatTheCrewKnow({ threshold, toggle }: { threshold: ThresholdView; toggle: Toggle }) {
  return (
    <WholeOrRead
      title={KNOWN}
      line={knownCount(threshold)}
      rot={0.9}
      open={toggle}
      whole={<KnownList threshold={threshold} />}
      wholeClass="ch-known"
      row
    />
  )
}
