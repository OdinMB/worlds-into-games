// The wait before a telling's first beat, step 1's spread while nothing of it has arrived. Left:
// the challenge's name and opening with the rite and customs sent as ribbons, the challenge's
// passage for the wait (on its own placard above a compact book, behind a *While they wait* Read
// chip on one), and the line that the crew step up; after a retold attempt, that the teller begins
// again. Right: the challenge on its stage, centred on the page, with the members sent forward at
// its lip. Nothing moves. Its styles are episode/episode.css's.

import type { SetOutRequest } from '../api/types'
import { crewArt } from '../art'
import { Page } from '../book/Book'
import { stepLabel, type Names } from '../book/names'
import { Cartouche, FigBox, Placard, StepRibbons } from '../book/paper'
import { STEPS } from '../book/route'
import type { OpenReading } from '../book/usePicker'
import { WholeOrRead } from '../book/WholeOrRead'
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
 * opens it in a reading, as the left page has no room for it there. The reading is the step's
 * left page's (`StepLeft`), so it stays open as the first beat replaces the wait. */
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
 * sent as ribbons, a passage to read while the crew wait, and the line that the crew step up;
 * after a retold attempt, that the teller begins again. */
export function WaitLeft({ episode, named, open }: EpisodePage & { open: OpenReading }) {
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
      <Aside>{WAITING}</Aside>
    </Page>
  )
}

/** The wait's right page: the challenge on its stage, centred on the page, the members sent
 * forward standing at its lip, each captioned with their name and stance. */
export function WaitRight({ episode, named }: EpisodePage) {
  const { challenge, committed } = episode
  return (
    <Page side="r" view="turn" className="v-wait">
      <StepRibbons n={1} of={STEPS} />
      <PlateStage challenge={challenge} className="s-wait">
        {committed !== null && committed.forward.length > 0 && (
          <div className="wait-crew">
            {committed.forward.map((choice) => (
              <div key={choice.member} className="wait-fig">
                <FigBox src={crewArt[choice.member]} alt="" />
                <span className="wait-cap">
                  <span>
                    <span className="nm">{named.crew(choice.member)}</span>
                    <span className="st">{named.stance(choice.stance)}</span>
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
