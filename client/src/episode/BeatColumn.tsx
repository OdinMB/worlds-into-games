// One page's column of a step's beats (ADR-0042): the shown beats packed onto this page of the
// open leaf, stacked from the top with a fixed gap, so a beat added under the last never moves the
// ones above. A beat is its picture beside its placard, alternating sides, its actor captioned. On
// a live page the column measures what episode/pack.ts packs from (kept by episode/measures.ts):
// on the left, its height on the leaf it draws and the swing to the other kind of leaf, and every
// arrived beat of the telling, drawn at the column's width in a probe nobody sees, hears or
// reaches; on the right, its room under the stage less what the step's ending keeps (`--cqroom`,
// episode/episode.css).

import { useEffectEvent, useLayoutEffect, useRef, type ReactNode } from 'react'

import type { BeatEvent, Challenge } from '../api/types'
import { artOf, beatPictures, challengeArt, crewArt, itemArt } from '../art'
import { speaksOf, type Names } from '../book/names'
import { usePageMode } from '../book/pageMode'
import { Cartouche, Cut } from '../book/paper'
import type { PageMeasures } from './measures'
import type { Side, Slot } from './pack'
import type { Step } from './playback'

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
        <BeatPicture beat={beat} plate={artOf(challengeArt, challenge.picture)} named={named} />
      </div>
      <div className={`placard ${lit.length ? 'lit' : ''}`} style={style}>
        <div className="pp">
          {/* The line is whole narration or speech and names its actor itself where it narrates,
              so the actor's name is a caption above it, never the start of its sentence. */}
          <p className="who">{speaksOf(beat.actor, challenge, named)}</p>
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

/** An element's laid-out height in px, unrounded and untouched by any tilt (a placard's rotate). */
function heightOf(element: Element | null): number {
  return element === null ? 0 : parseFloat(getComputedStyle(element).height) || 0
}

/** A column's height inside its padding, and the gap between its beats. */
function boxOf(column: HTMLElement): { inner: number; gap: number } {
  const style = getComputedStyle(column)
  const inner = heightOf(column) - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom)
  return { inner, gap: parseFloat(style.rowGap) || 0 }
}

/** The left column's measures: its height on the leaf it is drawn on, the swing to the other kind
 * of leaf (a continuation leaf trades the step's title cartouche for a foot holding Earlier, both
 * drawn in the probe to be measured), and each arrived beat's height by step, rounded up. */
function leftMeasures(column: HTMLElement, probe: HTMLElement, leaf: number): PageMeasures {
  const { inner, gap } = boxOf(column)
  const swing = heightOf(probe.querySelector('.ttl')) - heightOf(probe.querySelector('.foot'))
  const beats: Record<number, number[]> = {}
  for (const group of probe.querySelectorAll<HTMLElement>('[data-turn]')) {
    beats[Number(group.dataset.turn)] = Array.from(group.children, (beat) => Math.ceil(heightOf(beat)))
  }
  return { side: 'l', leaf, column: inner, swing, gap, beats }
}

/** The right column's room for beats: its height, less the ending's room and the gap before it. */
function rightMeasures(column: HTMLElement, ending: HTMLElement): PageMeasures {
  const { inner, gap } = boxOf(column)
  return { side: 'r', room: inner - heightOf(ending) - gap }
}

interface BeatColumnProps {
  side: Side
  /** The step's turn. */
  turn: number
  /** The step's beats, and the slots of those shown. */
  beats: readonly BeatEvent[]
  slots: readonly Slot[]
  leaf: number
  challenge: Challenge
  named: Names
  measure: (step: number, measures: PageMeasures) => void
  /** On the left page: every step of the telling, whose beats the probe measures, and the step's
   * title, for the cartouche it measures. */
  probe?: { steps: readonly Step[]; title: string }
  /** On the right page: what follows its beats, the step's ending. */
  children?: ReactNode
}

export function BeatColumn({
  side,
  turn,
  beats,
  slots,
  leaf,
  challenge,
  named,
  measure,
  probe,
  children,
}: BeatColumnProps) {
  const live = usePageMode() === 'live'
  const column = useRef<HTMLDivElement>(null)
  const probed = useRef<HTMLDivElement>(null)
  const ending = useRef<HTMLElement>(null)

  const report = () => {
    if (column.current === null) return
    if (side === 'l' && probed.current !== null) {
      measure(turn, leftMeasures(column.current, probed.current, leaf))
    } else if (side === 'r' && ending.current !== null) {
      measure(turn, rightMeasures(column.current, ending.current))
    }
  }
  // Measured before paint on every render, so a beat is placed before it can be shown; and again
  // whenever the columns or the probed beats change size (a resize, a late webfont).
  const onResize = useEffectEvent(report)
  useLayoutEffect(() => {
    if (live) report()
  })
  useLayoutEffect(() => {
    if (!live || typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(() => onResize())
    for (const element of [column.current, probed.current]) if (element) observer.observe(element)
    return () => observer.disconnect()
  }, [live])

  const here = slots.flatMap((slot, i) => (slot.leaf === leaf && slot.side === side ? [i] : []))
  return (
    <div className={side === 'l' ? 'beats fit' : 'beats rbeats'} ref={column}>
      {here.map((i) => (
        <Beat key={i} beat={beats[i]} index={i} challenge={challenge} named={named} />
      ))}
      {children}
      {live && probe && (
        <div className="probe" aria-hidden="true" inert>
          <div className="probe-in" ref={probed}>
            {probe.steps.map((step) => (
              <div key={step.turn} data-turn={step.turn}>
                {step.beats.map((beat, i) => (
                  <Beat key={i} beat={beat} index={i} challenge={challenge} named={named} />
                ))}
              </div>
            ))}
            <Cartouche>
              <div className="title">{probe.title}</div>
            </Cartouche>
            <div className="foot">
              <span className="plain">
                <span>Earlier</span>
              </span>
            </div>
          </div>
        </div>
      )}
      {live && side === 'r' && <i className="cq-room" ref={ending} aria-hidden="true" />}
    </div>
  )
}
