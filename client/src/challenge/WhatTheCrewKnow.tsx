// What the crew know of the threshold ahead, on the Challenge spread's left page under its
// opening: what is at stake, its signs, the hour and weather it is crossed in, the rumours heard
// on the road, then what recon turned up (rest/ReconFinds.tsx): the parts turned face-up and the
// clues heard at resting places, each with where. Drawn both ways (ADR-0026): written out on its
// placard on a book wider than 1100px, and on a narrower one a Read chip, with the count line of
// known.ts, that opens it in a reading.

import type { ThresholdView } from '../api/types'
import { ReadingChip } from '../book/controls'
import { Placard } from '../book/paper'
import type { Toggle } from '../book/usePicker'
import { ReconFinds } from '../rest/ReconFinds'
import { knownCount } from './known'

const KNOWN = 'What the crew know'

/** The list itself, under its heading, the same on the page and in the reading. */
function KnownList({ threshold }: { threshold: ThresholdView }) {
  const { challenge } = threshold
  return (
    <>
      <div className="pk-h">
        <span className="lab">{KNOWN}</span>
      </div>
      <ul className="known">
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
    <>
      <Placard className="ch-known whole-only">
        <KnownList threshold={threshold} />
      </Placard>
      <div className="act-row compact-only">
        <ReadingChip
          title={KNOWN}
          line={knownCount(threshold)}
          rot={0.9}
          onOpen={(anchor) => toggle(anchor, { label: KNOWN, body: <KnownList threshold={threshold} /> })}
        />
      </div>
    </>
  )
}
