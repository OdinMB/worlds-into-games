// *What the crew said* on the told page, under the told picture: each forward member's one line
// after the crossing, in their own voice, each under (on a compact book, after) the speaker's name,
// on a placard of its own. The picture gives way to it. Where the lines run too long for a compact
// page (said.ts), that page shows a Read chip that opens them in a reading instead, and a wider
// book still writes them out; both forms are drawn and the book's container query shows one
// (ADR-0026).

import type { Aftermath } from '../api/types'
import { ReadingChip } from '../book/controls'
import type { Names } from '../book/names'
import { Placard } from '../book/paper'
import type { Toggle } from '../book/usePicker'
import { saidIsLong } from './said'

const TITLE = 'What the crew said'

type Debrief = Aftermath['debrief']

function Lines({ debrief, named }: { debrief: Debrief; named: Names }) {
  return (
    <ul className="said">
      {debrief.map((line) => (
        <li key={line.member}>
          <span className="who">{named.crew(line.member)}</span> <span className="said-t">“{line.line}”</span>
        </li>
      ))}
    </ul>
  )
}

export function WhatTheCrewSaid({
  debrief,
  named,
  toggle,
}: {
  debrief: Debrief
  named: Names
  /** The page's picker, which opens the reading where the compact page has no room. */
  toggle: Toggle
}) {
  if (debrief.length === 0) return null
  const long = saidIsLong(debrief, named)
  return (
    <>
      <Placard className={`said-whole ${long ? 'whole-only' : ''}`}>
        <div className="lab">{TITLE}</div>
        <Lines debrief={debrief} named={named} />
      </Placard>
      {long && (
        <ReadingChip
          title={TITLE}
          line={debrief.map((line) => named.crew(line.member)).join(' · ')}
          rot={0.6}
          className="compact-only"
          onOpen={(anchor) =>
            toggle(anchor, {
              label: TITLE,
              body: (
                <>
                  <div className="pk-h">
                    <span className="lab">{TITLE}</span>
                  </div>
                  <Lines debrief={debrief} named={named} />
                </>
              ),
            })
          }
        />
      )}
    </>
  )
}
