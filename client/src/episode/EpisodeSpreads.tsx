// The episode's spreads, read a step at a time, each step spread naming its step in words on the
// left and counting it on the right with three ribbon bookmarks hung by the fold (the step read
// long). Before the first beat, the wait: on the left the challenge's name and opening with the
// rite and customs sent as ribbons, the challenge's passage for the wait (on its own placard above
// a compact book, behind a *While they wait* Read chip on one), and the line that the crew step
// up; on the right the challenge on its stage, centred on the page, with the members sent forward
// at its lip. A step: its title on the left over a
// column of its beats, and on the right a column of the beats that continue there, then the
// challenge on its stage, then the room for the step's ending right under it, all three in one
// place on every leaf (ADR-0044). The reader shows the beats one at a time, by a tap, a click,
// Space or Enter (episode/useReader.ts), each in the place packed for it (episode/BeatColumn.tsx):
// the left column, then the right one, then the step's next leaf, a further spread of the same step
// whose left page says *…, continued* over its beats with Earlier at its foot. The step's
// consequence (or, for a step that ended with none, a quiet slip saying so) is its own tap, under
// the stage on the step's last leaf, touching it. The right page's foot offers Go on while
// more of the step has arrived, *The teller goes on…*, disabled, while the next part has not, and
// Read on once its ending is shown, the first and last with a tapping hand and a small lift now
// and then once left untouched; under the all-at-once pace each part shows as it arrives
// (episode/useReader.ts).
// After the crossing, the encounter summary (the told page; no step label or running head says
// so): on the left the challenge's name on its cartouche, its plate on the stage, which gives way
// first, and the epilogue, set smaller the longer it runs; on the right *The crossing*, every
// Gained and Lost of its steps, what was given up and who stayed behind (episode/TheCrossing.tsx),
// then what the crew said, each forward member's line beside their bust
// (episode/WhatTheCrewSaid.tsx), and the told foot, its ticket larger than a plain one; an untold
// threshold keeps the plate on the left, and its one line and Set out again on the right. What the
// threshold kept hidden (its rolled parts, its hook, what decided it) stays hidden after the
// crossing too. Each page takes the episode as data, not the run's threshold ahead, with where its
// spreads lead, so a past episode is read the same way, its steps whole. Its own styles, so far
// the wait's passage and centred stage, the ribbons, the reveal's columns and cues, and the told
// page's: episode/episode.css.

import './episode.css'

import type { Challenge, Consequence, HistoryEntry, SetOutRequest } from '../api/types'
import { challengeArt, crewArt } from '../art'
import { Page } from '../book/Book'
import { useCarriedFocus, type FocusRef } from '../book/carriedFocus'
import { ReadingChip, Ticket } from '../book/controls'
import { ordinal, speaksOf, type Names } from '../book/names'
import { usePageMode } from '../book/pageMode'
import { Cartouche, Cut, ConsequenceCard, FigBox, Placard, QuietCard, Stage, StepRibbons, TapGlyph } from '../book/paper'
import { STEPS, type EpisodeRoute } from '../book/route'
import { usePicker, type OpenReading } from '../book/usePicker'
import { BeatColumn } from './BeatColumn'
import { crossingOf } from './crossing'
import { readOn } from './reading'
import { beginsAgain, type Playback, type Step } from './playback'
import type { ReaderView } from './reveal'
import { TheCrossing } from './TheCrossing'
import type { Reading } from './useReader'
import { WhatTheCrewSaid } from './WhatTheCrewSaid'

/** Where an episode's spreads lead: the hash of each of its spreads, and what the told page's
 * foot does: go on with the run (The road goes on, or Set out again after an untold threshold),
 * or turn back to the History spread a re-reading came from. */
export interface EpisodeLinks {
  to: (route: EpisodeRoute) => string
  foot: { kind: 'go-on'; goOn: () => void } | { kind: 'back'; href: string }
}

export interface Episode {
  challenge: Challenge
  playback: Playback
  links: EpisodeLinks
  /** The loadout sent, which the wait shows; null for a re-reading and after a reload. */
  committed: SetOutRequest | null
  /** The crossing's History entry, for what the told page sums up beyond the steps (what was
   * given up, who stayed behind); null until the threshold is told. */
  crossing: HistoryEntry | null
  /** The reader's snapshot of the step on show, and what its pages call (episode/useReader.ts). */
  reading: Reading
}

interface EpisodePage {
  episode: Episode
  named: Names
}

const UNTOLD = 'The teller could not tell this threshold. Nothing was gained or lost.'
const WAITING = 'The crew step up…'
const WHILE = 'While they wait'
const AGAIN = 'The teller loses the thread, and begins again.'

function plateOf(challenge: Challenge): string | undefined {
  return Object.hasOwn(challengeArt, challenge.picture) ? challengeArt[challenge.picture] : undefined
}

function stepLabel(n: number): string {
  return `The ${ordinal(n).toLowerCase()} step`
}

function Aside({ children }: { children: string }) {
  return (
    <Placard className="aside">
      <p className="read-s">{children}</p>
    </Placard>
  )
}

/** Whether step `n`'s spread is the wait before the first beat: step 1 before it opens, at the
 * start or after a retold attempt, while the telling has not ended. */
function waits(playback: Playback, n: number): boolean {
  return n === 1 && playback.status === 'waiting'
}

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
    <>
      <Placard className="wait-passage whole-only">{words}</Placard>
      <ReadingChip
        title={WHILE}
        line="the crew at the threshold"
        rot={0.7}
        className="wait-pick compact-only"
        onOpen={(anchor) => open(anchor, { label: WHILE, body: <div className="wait-read">{words}</div> })}
      />
    </>
  )
}

/** The wait's left page: the challenge's name and opening (fixed content), the rite and customs
 * sent as ribbons, a passage to read while the crew wait, and the line that the crew step up;
 * after a retold attempt, that the teller begins again. */
function WaitLeft({ episode, named, open }: EpisodePage & { open: OpenReading }) {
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
 * forward standing at its lip, each captioned with their name and stance. Nothing moves. */
function WaitRight({ episode, named }: EpisodePage) {
  const { challenge, committed } = episode
  const plate = plateOf(challenge)
  return (
    <Page side="r" view="turn" className="v-wait">
      <StepRibbons n={1} of={STEPS} />
      <Stage className="s-turn s-wait">
        {plate && <Cut src={plate} className="tab-pic cx" />}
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
      </Stage>
    </Page>
  )
}

/** The told page's foot, and a step's once the telling is untold: going on with the run is the
 * story's next page, so its ticket is larger than a plain one. */
function ToldFoot({ links, told }: { links: EpisodeLinks; told: boolean }) {
  const { foot } = links
  if (foot.kind === 'back') return <Ticket href={foot.href}>Back to History</Ticket>
  return (
    <Ticket className="go-on" onClick={foot.goOn}>
      {told ? 'The road goes on' : 'Set out again'}
    </Ticket>
  )
}

/** What step `n`'s pages show: the reader's snapshot, or, should a page be drawn before the reader
 * has one for this step, the step whole on one leaf. */
function stepView(episode: Episode, n: number, step: Step | undefined): ReaderView {
  const { view } = episode.reading
  if (view !== null && view.step === n) return view
  const beats = step?.beats.length ?? 0
  return {
    step: n,
    slots: Array.from({ length: beats }, () => ({ leaf: 1, side: 'l' as const })),
    ending: step?.ended ?? false,
    leaf: 1,
    leaves: 1,
    cue: readOn(episode.playback, n) === null ? null : 'read-on',
  }
}

/** A step's left page: the wait's while step 1 waits for its first beat, else the step's own. It
 * holds the wait's reading, so one opened during the wait stays open as the first beat replaces
 * the wait. */
export function StepLeft(props: EpisodePage & { n: number }) {
  const { toggle, picker } = usePicker()
  return (
    <>
      <LeftPage {...props} open={toggle} />
      {picker}
    </>
  )
}

function LeftPage({ episode, named, n, open }: EpisodePage & { n: number; open: OpenReading }) {
  const { challenge, playback, reading } = episode
  if (waits(playback, n)) return <WaitLeft episode={episode} named={named} open={open} />
  const step = playback.steps.find((s) => s.turn === n)
  const untold = playback.status === 'untold' && step === undefined
  const view = stepView(episode, n, step)
  const column = step && (
    <BeatColumn
      side="l"
      turn={n}
      beats={step.beats}
      slots={view.slots}
      leaf={view.leaf}
      challenge={challenge}
      named={named}
      measure={reading.measure}
      probe={{ steps: playback.steps, title: step.title }}
    />
  )
  // A continuation leaf: the step named again over the rest of its beats, and Earlier back.
  if (column && view.leaf > 1) {
    return (
      <Page
        side="l"
        view="turn"
        head={challenge.name}
        back={
          <Ticket className="back" onClick={reading.leafBack}>
            Earlier
          </Ticket>
        }
      >
        <h2 className="lab step" tabIndex={-1} data-start>
          {stepLabel(n)}, continued
        </h2>
        {column}
      </Page>
    )
  }
  return (
    <Page side="l" view="turn" head={challenge.name}>
      <div className="lab step">{stepLabel(n)}</div>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {step?.title ?? challenge.name}
        </h2>
      </Cartouche>
      {n === 1 && beginsAgain(playback) && <Aside>{AGAIN}</Aside>}
      {untold ? <Aside>{UNTOLD}</Aside> : (column ?? <Aside>{WAITING}</Aside>)}
    </Page>
  )
}

function Outcome({ consequence, challenge, named }: { consequence: Consequence; challenge: Challenge; named: Names }) {
  const target = consequence.target === null ? null : speaksOf(consequence.target, challenge, named)
  return <ConsequenceCard consequence={consequence} target={target} />
}

/** A cue ticket's room at the foot while it offers none, so the right column keeps its height. */
function FootHold() {
  return (
    <span className="plain cue foot-hold" aria-hidden="true">
      <span>Read on</span>
    </span>
  )
}

/** What the step's foot offers, from the reader, every state at one larger height: Go on while
 * more of the step has arrived, the teller's line, disabled, while the next part has not, Read on
 * once the step is shown whole. Go on and Read on carry the tapping hand, since a tap anywhere does
 * either, and on a live page give a small lift now and then once left untouched a while, counted
 * afresh from each step of the reader's progress. Focus on it carries over as one gives way to the
 * next. */
function StepCue({ episode, view, carry }: { episode: Episode; view: ReaderView; carry: FocusRef }) {
  const { reading, links, playback } = episode
  const live = usePageMode() === 'live'
  const next = readOn(playback, view.step)
  const nudge = live ? `${view.step}:${view.leaf}:${view.slots.length}:${view.ending}` : undefined
  switch (view.cue) {
    case 'go-on':
      return (
        <Ticket ref={carry} className="cue" nudge={nudge} onClick={reading.advance}>
          <TapGlyph />
          Go on
        </Ticket>
      )
    case 'loading':
      return (
        <Ticket ref={carry} className="cue teller" disabled onClick={reading.advance}>
          The teller goes on…
        </Ticket>
      )
    case 'read-on':
      return next === null ? (
        <FootHold />
      ) : (
        <Ticket ref={carry} className="cue" nudge={nudge} href={links.to(next)}>
          <TapGlyph />
          Read on
        </Ticket>
      )
    case null:
      return <FootHold />
  }
}

export function StepRight({ episode, named, n }: EpisodePage & { n: number }) {
  const { challenge, playback, links, reading } = episode
  const { carry } = useCarriedFocus()
  if (waits(playback, n)) return <WaitRight episode={episode} named={named} />
  const step = playback.steps.find((s) => s.turn === n)
  const view = stepView(episode, n, step)
  const plate = plateOf(challenge)
  const untoldHere = playback.status === 'untold' && step === undefined
  // The ending lands on the step's last leaf, in its room right under the stage (ADR-0044).
  const ending =
    step === undefined || !view.ending || view.leaf !== view.leaves ? null : step.consequence ? (
      <Outcome consequence={step.consequence} challenge={challenge} named={named} />
    ) : (
      <QuietCard />
    )
  return (
    <Page
      side="r"
      view="turn"
      foot={
        untoldHere ? (
          <ToldFoot links={links} told={false} />
        ) : (
          <StepCue episode={episode} view={view} carry={carry} />
        )
      }
    >
      <StepRibbons n={n} of={STEPS} />
      {/* drawn on every leaf, beats or none, so the stage and the ending's room never move */}
      <BeatColumn
        side="r"
        turn={n}
        beats={step?.beats ?? []}
        slots={view.slots}
        leaf={view.leaf}
        challenge={challenge}
        named={named}
        measure={reading.measure}
      />
      <Stage className="s-turn s-step">{plate && <Cut src={plate} className="tab-pic cx" />}</Stage>
      <div className="cq-slot">{ending}</div>
    </Page>
  )
}

/** The encounter summary's left page: the challenge's name on its cartouche, its plate on the
 * stage, which gives way first, and the epilogue under it. */
export function ToldLeft({ episode }: EpisodePage) {
  const { challenge, playback } = episode
  const told = playback.told
  const plate = plateOf(challenge)
  return (
    <Page side="l" view="turn" className="v-told" head={challenge.name}>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {challenge.name}
        </h2>
      </Cartouche>
      <Stage className="s-turn s-told">{plate && <Cut src={plate} className="tab-pic cx" />}</Stage>
      {told !== null && (
        <Placard className="epi">
          {/* its length sets its type (episode.css): the longer, the smaller */}
          <p className="read dc" style={{ '--chars': told.epilogue.length }}>
            {told.epilogue}
          </p>
        </Placard>
      )}
    </Page>
  )
}

/** The encounter summary's right page: the crossing, then what the crew said, or for an untold
 * threshold its one line; then the told foot. */
export function ToldRight({ episode, named }: EpisodePage) {
  const { challenge, playback, links } = episode
  const told = playback.told
  const { toggle, picker } = usePicker()
  return (
    <Page side="r" view="turn" className="v-told" foot={<ToldFoot links={links} told={told !== null} />}>
      {told === null ? (
        <Aside>{UNTOLD}</Aside>
      ) : (
        <>
          <TheCrossing
            crossing={crossingOf(playback.steps, episode.crossing)}
            challenge={challenge}
            named={named}
            toggle={toggle}
          />
          <WhatTheCrewSaid debrief={told.debrief} named={named} toggle={toggle} />
        </>
      )}
      {picker}
    </Page>
  )
}
