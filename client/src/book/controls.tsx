// What the player presses, each looking its part (the style kit's "Components"): the pinned
// chip for anything they can change or read in full (and two bare-icon picks: the Exchange
// arrows, and a gift's picture on a loadout card, whose cue tag names the gift), the adorned
// watch-job action, Set out, and the plain ticket for ordinary moves. A control that waits on the
// server is aria-disabled and opens nothing.

import type { CSSProperties, MouseEvent, ReactNode } from 'react'

import { uiArt } from '../art'
import { Cut, ExchangeArrows, GiftPic } from './paper'

interface PickProps {
  /** The cue shown on hover and focus: what pressing does (Choose who, Change stance, Exchange,
   * Read), or, on a bare icon, what it holds (a gift's name). */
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

/** A pick's button: named by its cue and what it holds, opening its picker on itself, and
 * aria-disabled, opening nothing, while the server answers. */
function PickButton({
  cue,
  label,
  className,
  style,
  busy,
  onOpen,
  children,
}: {
  cue: string
  label: string
  className: string
  style?: CSSProperties
  busy?: boolean
  onOpen: (anchor: HTMLElement) => void
  children: ReactNode
}) {
  return (
    <button
      type="button"
      className={className}
      data-cue={cue}
      aria-label={`${cue}: ${label}`}
      aria-haspopup="dialog"
      aria-disabled={busy || undefined}
      style={style}
      onClick={(event) => {
        if (!busy) onOpen(event.currentTarget)
      }}
    >
      {children}
    </button>
  )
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
    <PickButton cue={cue} label={label} className={`pick ${className}`} style={style} busy={busy} onOpen={onOpen}>
      {before}
      {chip}
    </PickButton>
  )
}

/** The Exchange pick drawn as its icon alone, two curved arrows, beside an item's picture where
 * the item is written out on a slip; the same picker and the same contract as the chip. */
export function ExchangeIcon({
  item,
  busy,
  onOpen,
}: {
  /** What the member carries, for its name: the item's name, or "nothing". */
  item: string
  busy?: boolean
  onOpen: (anchor: HTMLElement) => void
}) {
  return (
    <PickButton cue="Exchange" label={item} className="pick xicon" busy={busy} onOpen={onOpen}>
      <ExchangeArrows />
    </PickButton>
  )
}

/** A member's gift on a loadout card, drawn as its picture alone: hover and focus name it in the
 * cue tag, and pressing it opens its reading (the gift, its cost) in the page's popover (ADR-0028).
 * It changes nothing, so it is never busy and opens while a threshold is told. Drawn only for a
 * gift with a picture. */
export function GiftBadge({
  trait,
  name,
  member,
  onOpen,
}: {
  trait: string
  name: string
  /** Whose gift it is, for its accessible name: "Camel-Tongue: gift of Halima". */
  member: string
  onOpen: (anchor: HTMLElement) => void
}) {
  return (
    <PickButton cue={name} label={`gift of ${member}`} className="pick gift-badge" onOpen={onOpen}>
      <GiftPic trait={trait} />
    </PickButton>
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

/** The grandest action: the picture of the caravan setting off, the picture the button, over a
 * small terracotta caption that names it. */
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
      <img className="so-pic" src={uiArt.setOut} alt="" draggable={false} />
      <span className="so-cap">
        <span>{children}</span>
      </span>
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
