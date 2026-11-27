// The episode's spreads, read a step at a time. Before the first beat, the wait: on the left the
// challenge's name and opening with the rite and customs sent as ribbons, and the line that the
// crew step up; on the right the challenge on its stage with the members sent forward at its lip.
// A step: its title and its beats on the left, picture beside placard, alternating sides, each
// actor captioned; on the right the challenge on its stage, the step's consequence by paper, and
// Read on once the step has ended. After the threshold: on the left the epilogue, and the chip
// that opens the debrief (each forward member's line) in a reading popover; on the right, the
// chip that opens what was turned face-up, the told picture, and the told foot; an untold
// threshold shows its one line and Set out again. Each page takes the episode as data, not the
// run's threshold ahead, with where its spreads lead, so a past episode is read the same way.

import type { BeatEvent, Challenge, Consequence, Aftermath, Reveal, SetOutRequest } from '../api/types'
import { beatPictures, challengeArt, crewArt, itemArt, pictureArt } from '../art'
import { Page } from '../book/Book'
import { ReadingChip, Ticket } from '../book/controls'
import { ordinal, type Names } from '../book/names'
import { Cartouche, Cut, ConsequenceCard, FigBox, Placard, Stage } from '../book/paper'
import type { EpisodeRoute } from '../book/route'
import { usePicker } from '../book/usePicker'
import { readOn } from './reading'
import { revealCount } from './reveal'
import { beginsAgain, type Playback } from './playback'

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
}

interface EpisodePage {
  episode: Episode
  named: Names
  folio: number
}

const UNTOLD = 'The teller could not tell this threshold. Nothing was gained or lost.'
const WAITING = 'The crew step up…'
const AGAIN = 'The teller loses the thread, and begins again.'

function plateOf(challenge: Challenge): string | undefined {
  return Object.hasOwn(challengeArt, challenge.picture) ? challengeArt[challenge.picture] : undefined
}

/** Who a beat or a consequence speaks of: a member, an item, or the challenge itself. */
function nameOf(id: string, challenge: Challenge, named: Names): string {
  return id === challenge.id ? challenge.name : named.any(id)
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

const BEAT_LOOK: { rot: number; dk?: string }[] = [
  { rot: -0.6 },
  { rot: 0.7, dk: 'pb' },
  { rot: -0.4, dk: 'pc' },
]

const CREW_ART = new Set(Object.values(crewArt))
const CHALLENGE_ART = new Set(Object.values(challengeArt))

/** A beat's picture: the item it shows close up, else its first picture with art, else the
 * actor's portrait, else the challenge's plate. */
function BeatPicture({ beat, plate, named }: { beat: BeatEvent; plate: string | undefined; named: Names }) {
  const close = beat.close_up !== null && Object.hasOwn(itemArt, beat.close_up) ? beat.close_up : null
  if (close !== null) {
    return (
      <>
        <span className="close">
          <span className="pc pool">
            <i />
          </span>
          <Cut src={itemArt[close]} alt={named.item(close)} />
        </span>
        <span className="cap">{named.item(close)}</span>
      </>
    )
  }
  const [src] = beatPictures(beat.pictures, crewArt[beat.actor], plate)
  if (src === undefined) return null
  const look = CHALLENGE_ART.has(src) ? 'tree' : CREW_ART.has(src) ? 'fig' : ''
  return <Cut src={src} className={look} />
}

function Beat({
  beat,
  index,
  challenge,
  named,
}: {
  beat: BeatEvent
  index: number
  challenge: Challenge
  named: Names
}) {
  const look = BEAT_LOOK[index % BEAT_LOOK.length]
  const lit = beat.lights.map(named.prep).filter((name): name is string => name !== null)
  const style: Record<string, string> = { '--rot': `${look.rot}deg` }
  if (look.dk) style['--dk'] = `var(--dk-${look.dk})`
  return (
    <div className={`beat ${index % 2 ? 'flip' : ''}`}>
      <div className="bp">
        <BeatPicture beat={beat} plate={plateOf(challenge)} named={named} />
      </div>
      <div className={`placard ${lit.length ? 'lit' : ''}`} style={style}>
        <div className="pp">
          {/* The line is whole narration or speech and names its actor itself where it narrates,
              so the actor's name is a caption above it, never the start of its sentence. */}
          <p className="who">{nameOf(beat.actor, challenge, named)}</p>
          <p className="read-s">{beat.line}</p>
        </div>
        {lit.length > 0 && (
          <div className="lit-ribs">
            {lit.map((name) => (
              <div key={name} className="lit-rib">
                <span>{name}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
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

/** The wait's left page: the challenge's name and opening (fixed content), the rite and customs
 * sent as ribbons, and the line that the crew step up; after a retold attempt, that the teller
 * begins again. */
function WaitLeft({ episode, named, folio }: EpisodePage) {
  const { challenge, playback, committed } = episode
  const pieces = sentPieces(committed, named)
  return (
    <Page side="l" view="turn" className="v-wait" head={challenge.name} folio={folio}>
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
      {beginsAgain(playback) && <Aside>{AGAIN}</Aside>}
      <Aside>{WAITING}</Aside>
    </Page>
  )
}

/** The wait's right page: the challenge on its stage, the members sent forward standing at its
 * lip, each captioned with their name and stance. Nothing moves. */
function WaitRight({ episode, named, folio }: EpisodePage) {
  const { challenge, committed } = episode
  const plate = plateOf(challenge)
  return (
    <Page side="r" view="turn" className="v-wait" head={stepLabel(1)} folio={folio + 1}>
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

/** The told page's foot, and a step's once the telling is untold. */
function ToldFoot({ links, told }: { links: EpisodeLinks; told: boolean }) {
  const { foot } = links
  if (foot.kind === 'back') return <Ticket href={foot.href}>Back to History</Ticket>
  return <Ticket onClick={foot.goOn}>{told ? 'The road goes on' : 'Set out again'}</Ticket>
}

export function StepLeft({ episode, named, folio, n }: EpisodePage & { n: number }) {
  const { challenge, playback } = episode
  if (waits(playback, n)) return <WaitLeft episode={episode} named={named} folio={folio} />
  const step = playback.steps.find((s) => s.turn === n)
  const untold = playback.status === 'untold' && step === undefined
  return (
    <Page side="l" view="turn" head={challenge.name} folio={folio}>
      <div className="lab step">{stepLabel(n)}</div>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {step?.title ?? challenge.name}
        </h2>
      </Cartouche>
      {n === 1 && beginsAgain(playback) && <Aside>{AGAIN}</Aside>}
      {untold ? (
        <Aside>{UNTOLD}</Aside>
      ) : step === undefined ? (
        <Aside>{WAITING}</Aside>
      ) : (
        <div className="beats fit">
          {step.beats.map((beat, index) => (
            <Beat key={index} beat={beat} index={index} challenge={challenge} named={named} />
          ))}
        </div>
      )}
    </Page>
  )
}

function Outcome({ consequence, challenge, named }: { consequence: Consequence; challenge: Challenge; named: Names }) {
  const target = consequence.target === null ? null : nameOf(consequence.target, challenge, named)
  return <ConsequenceCard consequence={consequence} target={target} />
}

export function StepRight({ episode, named, folio, n }: EpisodePage & { n: number }) {
  const { challenge, playback, links } = episode
  if (waits(playback, n)) return <WaitRight episode={episode} named={named} folio={folio} />
  const step = playback.steps.find((s) => s.turn === n)
  const next = readOn(playback, n)
  const plate = plateOf(challenge)
  const untoldHere = playback.status === 'untold' && step === undefined
  const foot = untoldHere ? (
    <ToldFoot links={links} told={false} />
  ) : next !== null ? (
    <Ticket href={links.to(next)}>Read on</Ticket>
  ) : undefined
  return (
    <Page side="r" view="turn" head={stepLabel(n)} folio={folio + 1} foot={foot}>
      <Stage className="s-turn">{plate && <Cut src={plate} className="tab-pic cx" />}</Stage>
      {step?.consequence && (
        <Outcome consequence={step.consequence} challenge={challenge} named={named} />
      )}
    </Page>
  )
}

const SAID = 'What the crew said'

/** The debrief, read in its popover: each forward member's line in their own voice. */
function Said({ debrief, named }: { debrief: Aftermath['debrief']; named: Names }) {
  return (
    <>
      <div className="pk-h">
        <span className="lab">{SAID}</span>
      </div>
      <ul className="said">
        {debrief.map((line) => (
          <li key={line.member}>
            <p className="who">{named.crew(line.member)}</p>
            <p>“{line.line}”</p>
          </li>
        ))}
      </ul>
    </>
  )
}

export function ToldLeft({ episode, named, folio }: EpisodePage) {
  const { challenge, playback } = episode
  const told = playback.told
  const { toggle, picker } = usePicker()
  return (
    <Page side="l" view="turn" className="v-told" head={challenge.name} folio={folio}>
      <div className="lab step">After the threshold</div>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {challenge.name}
        </h2>
      </Cartouche>
      {told === null ? (
        <Aside>{UNTOLD}</Aside>
      ) : (
        <>
          <Placard className="epi">
            <p className="read dc">{told.epilogue}</p>
          </Placard>
          {told.debrief.length > 0 && (
            <ReadingChip
              title={SAID}
              line={told.debrief.map((line) => named.crew(line.member)).join(' · ')}
              rot={-0.6}
              onOpen={(anchor) =>
                toggle(anchor, { label: SAID, body: <Said debrief={told.debrief} named={named} /> })
              }
            />
          )}
        </>
      )}
      {picker}
    </Page>
  )
}

const FACE_UP = 'Turned face-up'

/** What the threshold turned face-up, read in its popover: its parts, what it knew of the crew,
 * and what decided it. */
function Revealed({ reveal, challenge, named }: { reveal: Reveal; challenge: Challenge; named: Names }) {
  const { hook } = reveal
  return (
    <>
      <div className="pk-h">
        <span className="lab">{FACE_UP}</span>
      </div>
      <ul className="known">
        {reveal.parts.map((part) => (
          <li key={part.slot}>
            <span className="lab">{part.label}:</span> {part.facts}
          </li>
        ))}
        {hook && (
          <li>
            <em>{hook.line}</em>
            {hook.subject && ` (${nameOf(hook.subject, challenge, named)})`}
          </li>
        )}
        {reveal.deciding.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
    </>
  )
}

export function ToldRight({ episode, named, folio }: EpisodePage) {
  const { challenge, playback, links } = episode
  const told = playback.told
  const { toggle, picker } = usePicker()
  const picture = (told && pictureArt(told.picture)) ?? plateOf(challenge)
  return (
    <Page
      side="r"
      view="turn"
      className="v-told"
      head="After the threshold"
      folio={folio + 1}
      foot={<ToldFoot links={links} told={told !== null} />}
    >
      {told !== null && (
        <ReadingChip
          title={FACE_UP}
          line={revealCount(told.reveal)}
          rot={0.8}
          onOpen={(anchor) =>
            toggle(anchor, {
              label: FACE_UP,
              body: <Revealed reveal={told.reveal} challenge={challenge} named={named} />,
            })
          }
        />
      )}
      <div className="h-pic">{picture && <Cut src={picture} />}</div>
      {picker}
    </Page>
  )
}
