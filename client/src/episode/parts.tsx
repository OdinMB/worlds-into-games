// The pieces the episode's pages share (episode/EpisodeSpreads.tsx, episode/TheWait.tsx): the
// page props they take, the plain lines a page may say on an aside, and the challenge's plate on
// its stage, which the wait, every step leaf and the told page draw.

import type { ReactNode } from 'react'

import type { Challenge } from '../api/types'
import { artOf, challengeArt } from '../art'
import type { Names } from '../book/names'
import { Cut, Placard, Stage } from '../book/paper'
import type { Episode } from './EpisodeSpreads'

export interface EpisodePage {
  episode: Episode
  named: Names
}

export const UNTOLD = 'The teller could not tell this threshold. Nothing was gained or lost.'
export const WAITING = 'The crew step up…'
export const AGAIN = 'The teller loses the thread, and begins again.'

/** A plain line on its own small placard. */
export function Aside({ children }: { children: string }) {
  return (
    <Placard className="aside">
      <p className="read-s">{children}</p>
    </Placard>
  )
}

/** The challenge's plate on the episode's stage (`s-wait`, `s-step`, `s-told` say where), with
 * whatever else stands on it. */
export function PlateStage({
  challenge,
  className,
  children,
}: {
  challenge: Challenge
  className: string
  children?: ReactNode
}) {
  const plate = artOf(challengeArt, challenge.picture)
  return (
    <Stage className={`s-turn ${className}`}>
      {plate && <Cut src={plate} className="tab-pic cx" />}
      {children}
    </Stage>
  )
}
