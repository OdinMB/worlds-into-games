// The wait before a telling's first beat, step 1's spread until the player goes on from it (ADR-0072).
// Left: the challenge's name and opening with the rite and customs sent as ribbons, the challenge's
// passage for the wait (on its own placard above a compact book, behind a *While they wait* Read
// chip on one), and the line that the crew step up, then that the teller is ready; after a retold
// attempt, that the teller begins again. Right: the challenge on its stage, centred on the page,
// with the members sent forward at its lip, and at the foot the ticket: disabled while nothing has
// arrived, then Go on, on a terracotta sheet in lamplight, brought on screen and lifting now and then
// until it is pressed. Its styles are episode/episode.css's.

import { useCallback } from 'react'

import type { SetOutRequest } from '../api/types'
import { Page } from '../book/Book'
import type { FocusRef } from '../book/carriedFocus'
import { Ticket } from '../book/controls'
import { stepLabel, type Names } from '../book/names'
import { usePageMode } from '../book/pageMode'
import { Cartouche, FigBox, Placard, StepRibbons, TapGlyph } from '../book/paper'
import { STEPS } from '../book/route'
import type { OpenReading } from '../book/usePicker'
import { WholeOrRead } from '../book/WholeOrRead'
import { READY } from './announce'
import { AGAIN, Aside, PlateStage, WAITING, type EpisodePage } from './parts'
import { beginsAgain } from './playback'

const WHILE = 'While they wait'

/** The rite and customs sent, by name, in the order chosen. */
function sentPieces(committed: SetOutRequest | null, named: Names): string[] {
  if (committed === null) return []
  return [committed.rite, ...committed.customs]
    .map((id) => (id === null ? null : named.prep(id)))
    .filter((name): name is string => name !== null)
}

/** The wait's passage, the player's to read while the crew wait (fixed content, never the
 * arbiter's): written out on its own placard above a compact book, and on one a Read chip that
 * opens it in a reading, as the left page has no room for it there. */
function WaitPassage({ passage, open }: { passage: string; open: OpenReading }) {
  const words = <p className="read-s">{passage}</p>
  return (
    <WholeOrRead
      title={WHILE}
      line="the crew at the threshold"
      rot={0.7}
      open={open}
      whole={words}
      read={<div className="wait-read">{words}</div>}
      wholeClass="wait-passage"
      chipClass="wait-pick"
    />
  )
}

/** The wait's left page: the challenge's name and opening (fixed content), the rite and customs
 * sent as ribbons, a passage to read while the crew wait, and the line that the crew step up, or
 * once `ready` that the teller is; after a retold attempt, that the teller begins again. */
export function WaitLeft({ episode, named, open, ready }: EpisodePage & { open: OpenReading; ready: boolean }) {
  const { challenge, playback, committed } = episode
  const pieces = sentPieces(committed, named)
  return (
    <Page side="l" view="turn" className="v-wait" head={challenge.name}>
      <div className="lab step">{stepLabel(1)}</div>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {challenge.name}
        </h2>
      </Cartouche>
      <Placard className="wait-open">
        <p className="read dc">{challenge.opening}</p>
      </Placard>
      {pieces.length > 0 && (
        <div className="wait-ribs" aria-label={`Sent: ${pieces.join(', ')}`}>
          {pieces.map((name) => (
            <div key={name} className="lit-rib">
              <span>{name}</span>
            </div>
          ))}
        </div>
      )}
      <WaitPassage passage={challenge.wait_passage} open={open} />
      {beginsAgain(playback) && <Aside>{AGAIN}</Aside>}
      <Aside>{ready ? READY : WAITING}</Aside>
    </Page>
  )
}

/** The wait's right page: the challenge on its stage, centred on the page, the members sent
 * forward standing at its lip, each captioned with their name and any stance, and the ticket that
 * leaves the wait once the telling is `ready`. */
export function WaitRight({
  episode,
  named,
  ready,
  goOn,
  carry,
}: EpisodePage & { ready: boolean; goOn: () => void; carry: FocusRef }) {
  const { challenge, committed } = episode
  const live = usePageMode() === 'live'
  // On a phone too low for the whole book the foot lies below the screen's edge.
  const carryIntoView = useCallback<FocusRef>(
    (element) => {
      if (live) element?.scrollIntoView?.({ block: 'nearest' })
      return carry(element)
    },
    [carry, live],
  )
  const ticket = ready ? (
    <Ticket ref={carryIntoView} className="cue ready" nudge={live ? 'ready' : undefined} onClick={goOn}>
      <TapGlyph />
      Go on
    </Ticket>
  ) : (
    <Ticket ref={carry} className="cue teller" disabled onClick={goOn}>
      The teller begins…
    </Ticket>
  )
  return (
    <Page side="r" view="turn" className="v-wait" foot={ticket}>
      <StepRibbons n={1} of={STEPS} />
      <PlateStage challenge={challenge} className="s-wait">
        {committed !== null && committed.forward.length > 0 && (
          <div className="wait-crew">
            {committed.forward.map((choice) => (
              <div key={choice.member} className="wait-fig">
                <FigBox member={choice.member} />
                <span className="wait-cap">
                  <span>
                    <span className="nm">{named.crew(choice.member)}</span>
                    {choice.stance !== null && <span className="st">{named.stance(choice.stance)}</span>}
                  </span>
                </span>
              </div>
            ))}
          </div>
        )}
      </PlateStage>
    </Page>
  )
}
