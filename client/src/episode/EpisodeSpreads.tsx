// The episode's spreads, read a step at a time. A step: its title and its beats on the left,
// picture beside placard, alternating sides, each actor captioned; on the right the challenge on
// its stage, the step's consequence by paper, and Read on once the step has ended. After the
// threshold: the epilogue and the debrief on the left, what was turned face-up on the right, and
// The road goes on; an untold threshold shows its one line and Set out again. Each page takes
// the episode as data, not the run's threshold ahead, so a past episode can be read the same way.

import type { BeatEvent, Challenge, Consequence } from '../api/types'
import { beatPictures, challengeArt, crewArt, itemArt, pictureArt } from '../art'
import { Page } from '../book/Book'
import { Ticket } from '../book/controls'
import { ordinal, type Names } from '../book/names'
import { Cartouche, Cut, ConsequenceCard, Placard, Stage } from '../book/paper'
import { toHash } from '../book/route'
import { readOn } from './reading'
import { beginsAgain, type Playback } from './playback'

export interface Episode {
  challenge: Challenge
  playback: Playback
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

export function StepLeft({ episode, named, folio, n }: EpisodePage & { n: number }) {
  const { challenge, playback } = episode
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

export function StepRight({
  episode,
  named,
  folio,
  n,
  goOn,
}: EpisodePage & { n: number; goOn: () => void }) {
  const { challenge, playback } = episode
  const step = playback.steps.find((s) => s.turn === n)
  const next = readOn(playback, n)
  const plate = plateOf(challenge)
  const untoldHere = playback.status === 'untold' && step === undefined
  const foot = untoldHere ? (
    <Ticket onClick={goOn}>Set out again</Ticket>
  ) : next !== null ? (
    <Ticket href={toHash(next)}>Read on</Ticket>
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

export function ToldLeft({ episode, named, folio }: EpisodePage) {
  const { challenge, playback } = episode
  const told = playback.told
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
        <div className="fit">
          <Placard className="epi">
            <p className="read dc">{told.epilogue}</p>
          </Placard>
          <ul className="debrief">
            {told.debrief.map((line, i) => (
              <li key={line.member}>
                <Placard rot={i % 2 ? 0.6 : -0.5} dk={i % 2 ? 'pb' : 'pc'}>
                  <p className="who">{named.crew(line.member)}</p>
                  <p className="read-s">“{line.line}”</p>
                </Placard>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Page>
  )
}

export function ToldRight({ episode, named, folio, goOn }: EpisodePage & { goOn: () => void }) {
  const { challenge, playback } = episode
  const told = playback.told
  const picture = (told && pictureArt(told.picture)) ?? plateOf(challenge)
  const hook = told?.reveal.hook ?? null
  return (
    <Page
      side="r"
      view="turn"
      className="v-told"
      head="After the threshold"
      folio={folio + 1}
      foot={<Ticket onClick={goOn}>{told === null ? 'Set out again' : 'The road goes on'}</Ticket>}
    >
      {told !== null && (
        <div className="fit">
          <Placard className="reveal">
            <div className="lab">Turned face-up</div>
            <ul className="known read-s">
              {told.reveal.parts.map((part) => (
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
              {told.reveal.deciding.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </Placard>
        </div>
      )}
      <div className="h-pic">{picture && <Cut src={picture} />}</div>
    </Page>
  )
}
