// What the player presses, each looking its part (the style kit's "Components"): the pinned
// chip for anything they can change or read in full (and two bare-icon picks: the Exchange
// arrows, and a gift's picture on a loadout card or a crew pick slot, whose cue tag names the
// gift, with the row of them over a member's figure), the adorned action of a resting place, Set
// out, and the plain ticket for ordinary moves. A control that waits on the server is
// aria-disabled and opens nothing.

import type { CSSProperties, MouseEvent, ReactNode } from 'react'

import type { Trait } from '../api/types'
import { artOf, traitArt, uiArt } from '../art'
import { giftArrangement } from './giftArrangement'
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

/** A member's gift on a loadout card or a crew pick slot, drawn as its picture alone: hover and focus name it in the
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

/** A member's gifts over their figure, on a loadout card and a crew pick slot: a badge for each
 * gift with a picture, each opening the gift in the page's reading through `onOpen`; nothing where
 * none has a picture. */
export function CardGifts({
  member,
  name,
  traits,
  onOpen,
}: {
  /** The member's crew id, which picks the arrangement the owner is comparing (TEMPORARY). */
  member: string
  /** Their name, for each badge's accessible name. */
  name: string
  traits: Trait[]
  onOpen: (anchor: HTMLElement, trait: Trait) => void
}) {
  const pictured = traits.filter((trait) => artOf(traitArt, trait.id) !== undefined)
  if (pictured.length === 0) return null
  return (
    <div className="card-gifts" data-arrange={giftArrangement(member)}>
      {pictured.map((trait) => (
        <GiftBadge
          key={trait.id}
          trait={trait.id}
          name={trait.name}
          member={name}
          onOpen={(anchor) => onOpen(anchor, trait)}
        />
      ))}
    </div>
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

interface RestActionButtonProps {
  title: string
  /** What it costs, and why it is not offered where it is not: "a spare · nobody wounded". */
  cost: string
  /** Taken this visit: a pale tag pinned to its right end says so (its fade is `disabled`'s). */
  taken: boolean
  /** Not offered (taken, none left, nothing to pay with, ...): aria-disabled, opening nothing. */
  disabled: boolean
  /** Pressing it opens a picker first (what pays for it, whose wound, what to learn). */
  asks: boolean
  busy?: boolean
  onClick: (anchor: HTMLElement) => void
}

/** An action at a resting place, adorned: a double frame with stitched border, lozenges and the
 * lantern hanging at its left, its name and its cost; once taken, a pinned tag at its right end. */
export function RestActionButton({ title, cost, taken, disabled, asks, busy, onClick }: RestActionButtonProps) {
  return (
    <button
      type="button"
      className="watch-act"
      aria-disabled={disabled || busy || undefined}
      aria-haspopup={disabled || !asks ? undefined : 'dialog'}
      aria-label={`${title}, ${cost}${taken ? ', taken' : ''}`}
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
      {taken && (
        <span className="wa-taken" aria-hidden="true">
          <i className="pin" />
          <span>taken</span>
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
