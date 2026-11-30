// *What the crew said* on the told page, under the crossing: each forward member's one line after
// the crossing, in their own voice, beside the speaker's bust, the name over the line (on a book up
// to 960px the line runs on after the name), on a placard of its own. Where the lines run too long
// for a compact page (said.ts), every book shows a Read chip that opens them, busts and all, in a
// reading instead: the crossing above them leaves a wider book no more room in lines.

import type { Aftermath } from '../api/types'
import { crewArt } from '../art'
import { ReadingChip } from '../book/controls'
import type { Names } from '../book/names'
import { FigBox, Placard } from '../book/paper'
import type { Toggle } from '../book/usePicker'
import { saidIsLong } from './said'

const TITLE = 'What the crew said'

type Debrief = Aftermath['debrief']

function Lines({ debrief, named }: { debrief: Debrief; named: Names }) {
  return (
    <ul className="said">
      {debrief.map((line) => (
        <li key={line.member}>
          <FigBox src={crewArt[line.member]} alt="" className="bust said-bust" />
          <span className="said-b">
            <span className="who">{named.crew(line.member)}</span> <span className="said-t">“{line.line}”</span>
          </span>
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
  if (!saidIsLong(debrief, named)) {
    return (
      <Placard className="said-whole">
        <div className="lab">{TITLE}</div>
        <Lines debrief={debrief} named={named} />
      </Placard>
    )
  }
  return (
    <ReadingChip
      title={TITLE}
      line={debrief.map((line) => named.crew(line.member)).join(' · ')}
      rot={0.6}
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
  )
}
