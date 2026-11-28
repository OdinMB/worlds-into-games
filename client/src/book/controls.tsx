// What the player presses, each looking its part (the style kit's "Components"): the pinned
// chip for anything they can change or read in full, the adorned watch-job action, Set out, and
// the plain ticket for ordinary moves. A control that waits on the server is aria-disabled and
// opens nothing.

import type { MouseEvent, ReactNode } from 'react'

import { uiArt } from '../art'
import { Cut } from './paper'

interface PickProps {
  /** The change cue shown on hover and focus: Choose who, Change stance, Exchange, ... */
  cue: string
  /** What the chip holds now, for its accessible name. */
  label: string
  className?: string
  rot?: number
  /** A picture drawn above the chip (a crew figure, an empty niche). */
  before?: ReactNode
  children: ReactNode
  /** Opens the chip's picker on its own button; null draws a plain placard that opens nothing. */
  onOpen: ((anchor: HTMLElement) => void) | null
  busy?: boolean
}

/** The clickable chip: a pinned paper chip with a terracotta chevron. */
export function Pick({ cue, label, className = '', rot = 0, before, children, onOpen, busy }: PickProps) {
  const chip = (
    <span className="chip">
      <span className="pp">{children}</span>
      <i className="pin" aria-hidden="true" />
      <i className="chev" aria-hidden="true" />
    </span>
  )
  const style = { '--rot': `${rot}deg` }
  if (onOpen === null) {
    return (
      <span className={`pick still ${className}`} style={style}>
        {before}
        {chip}
      </span>
    )
  }
  return (
    <button
      type="button"
      className={`pick ${className}`}
      data-cue={cue}
      aria-label={`${cue}: ${label}`}
      aria-haspopup="dialog"
      aria-disabled={busy || undefined}
      style={style}
      onClick={(event) => {
        if (!busy) onOpen(event.currentTarget)
      }}
    >
      {before}
      {chip}
    </button>
  )
}

/** A chip that opens a reading (book/Reading.tsx) where a page has more words than room: its
 * title, and an italic line on what the reading holds. It changes nothing, so it opens even while
 * the server answers or a threshold is told. */
export function ReadingChip({
  title,
  line,
  rot,
  className = '',
  onOpen,
}: {
  title: string
  line: string
  rot?: number
  className?: string
  onOpen: (anchor: HTMLElement) => void
}) {
  return (
    <Pick cue="Read" label={`${title}, ${line}`} className={`read-pick ${className}`} rot={rot} onOpen={onOpen}>
      <span className="rp-t">{title}</span>
      <span className="rp-c">{line}</span>
    </Pick>
  )
}

export interface Worker {
  name: string
  picture: string | undefined
}

interface WatchActionProps {
  title: string
  /** What it spends: "spends a watch job · 1 left tonight". */
  cost: string
  /** Who works the job tonight, pinned to its right end. */
  workers: Worker[]
  /** How a worker is named on their chip: "Selma", or "Selma scouted". */
  label?: (name: string) => string
  /** No job can be given here (none left, no one free, the night over, a threshold told). */
  disabled: boolean
  busy?: boolean
  onClick: (anchor: HTMLElement) => void
}

/** An action that spends a watch job: a double frame with stitched border, lozenges and the
 * lantern hanging at its left, and whoever works it pinned at its right. */
export function WatchAction({
  title,
  cost,
  workers,
  label = (name) => name,
  disabled,
  busy,
  onClick,
}: WatchActionProps) {
  const names = workers.map((worker) => label(worker.name))
  return (
    <button
      type="button"
      className={`watch-act ${workers.length ? 'has-wk' : ''}`}
      style={{ '--wkn': workers.length || 1 }}
      aria-disabled={disabled || busy || undefined}
      aria-haspopup={disabled ? undefined : 'dialog'}
      aria-label={`${title}, ${cost}${names.length ? ` · ${names.join(', ')}` : ''}`}
      onClick={(event) => {
        if (!disabled && !busy) onClick(event.currentTarget)
      }}
    >
      <span className="wa-frame">
        <span className="wa-in">
          <i className="wa-dm t" />
          <i className="wa-dm b" />
          <span className="wa-t">{title}</span>
          <span className="wa-c">{cost}</span>
        </span>
      </span>
      <Cut src={uiArt.lantern} className="wa-tok" />
      {workers.length > 0 && (
        <span className="wks" aria-hidden="true">
          {workers.map((worker, i) => (
            <span key={worker.name} className="wk">
              <span className="wk-cam">
                <span>{worker.picture && <img src={worker.picture} alt="" />}</span>
              </span>
              <i className="pin" />
              <span className="wk-tag">
                <span>{names[i]}</span>
              </span>
            </span>
          ))}
        </span>
      )}
    </button>
  )
}

/** The grandest action: a three-layer arch with a star at its head and two tassels. */
export function SetOut({
  children,
  disabled,
  onClick,
}: {
  children: ReactNode
  disabled: boolean
  onClick: () => void
}) {
  return (
    <button
      type="button"
      className="setout"
      aria-disabled={disabled || undefined}
      onClick={() => {
        if (!disabled) onClick()
      }}
    >
      <span className="so-a">
        <span className="so-b">
          <span className="so-c">
            <i className="so-star" aria-hidden="true" />
            {children}
          </span>
        </span>
      </span>
      <i className="tas l" aria-hidden="true" />
      <i className="tas r" aria-hidden="true" />
    </button>
  )
}

type TicketProps = {
  children: ReactNode
  className?: string
} & (
  | { href: string; onClick?: undefined; disabled?: undefined }
  | { href?: undefined; onClick: (anchor: HTMLElement) => void; disabled?: boolean }
)

/** A plain action: one ochre ticket, notched left and pointed right; a link for a turn of the
 * page, a button for anything else. */
export function Ticket(props: TicketProps) {
  const { children, className = '' } = props
  if (props.href !== undefined) {
    return (
      <a className={`plain ${className}`} href={props.href}>
        <span>{children}</span>
      </a>
    )
  }
  const { onClick, disabled } = props
  return (
    <button
      type="button"
      className={`plain ${className}`}
      aria-disabled={disabled || undefined}
      onClick={(event: MouseEvent<HTMLButtonElement>) => {
        if (!disabled) onClick(event.currentTarget)
      }}
    >
      <span>{children}</span>
    </button>
  )
}
