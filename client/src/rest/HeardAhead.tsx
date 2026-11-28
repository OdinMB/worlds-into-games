// What the crew have heard of the road ahead (rest/heard.ts), on the Resting place spread's left
// page under the place's description: threshold by threshold, its picture, name and place on the
// road, then its parts turned face-up and its clues, each with where it was heard
// (rest/ReconFinds.tsx). Drawn both ways
// (ADR-0026): written out on its placard on a book wider than 1100px, and on a narrower one a Read
// chip, with heard.ts's count line, that opens it in a reading; a plain line while nothing is
// heard.

import type { RunView } from '../api/types'
import { artOf, challengeArt } from '../art'
import { ReadingChip } from '../book/controls'
import { ordinal } from '../book/names'
import { Placard } from '../book/paper'
import type { Toggle } from '../book/usePicker'
import { heardAhead, heardCount, type Heard } from './heard'
import { ReconFinds } from './ReconFinds'

const HEARD = 'Heard of the road ahead'

/** The list under its heading, the same on the page and in the reading. */
function HeardList({ heard }: { heard: Heard[] }) {
  return (
    <>
      <div className="pk-h">
        <span className="lab">{HEARD}</span>
      </div>
      <ul className="heard">
        {heard.map((one) => {
          const plate = artOf(challengeArt, one.picture)
          return (
            <li key={one.index}>
              <div className="hd-head">
                {plate && <img className="ipic hd-pic" src={plate} alt="" draggable={false} />}
                <span className="hd-nm">{one.name}</span>
                <span className="hd-ord">{ordinal(one.index + 1).toLowerCase()} threshold</span>
              </div>
              <ul className="known">
                <ReconFinds finds={one} />
              </ul>
            </li>
          )
        })}
      </ul>
    </>
  )
}

export function HeardAhead({ run, toggle }: { run: RunView; toggle: Toggle }) {
  const heard = heardAhead(run)
  if (heard.length === 0) return <p className="heard-none">Nothing heard yet of the road ahead.</p>
  return (
    <>
      <Placard className="hd-whole whole-only">
        <HeardList heard={heard} />
      </Placard>
      <div className="act-row compact-only">
        <ReadingChip
          title={HEARD}
          line={heardCount(heard)}
          rot={0.9}
          onOpen={(anchor) => toggle(anchor, { label: HEARD, body: <HeardList heard={heard} /> })}
        />
      </div>
    </>
  )
}
