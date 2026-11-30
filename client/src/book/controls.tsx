// What the player presses, each looking its part (the style kit's "Components"): the pinned
// chip for anything they can change or read in full (and five bare picks: the Exchange arrows, a
// gift's picture on a loadout card or a crew pick slot, the one mark that gathers a member's gifts
// there on a compact book, the item a member brings on a crew pick slot, and a carrier's bust on
// an Items slip), the adorned
// action of a resting place, Set out, and the plain ticket for ordinary moves. A control that
// waits on the server is aria-disabled and opens nothing. A pick may carry a tip, its details
// shown on hover and keyboard focus (a gift's words and cost, an item's description, the same
// item tip on a loadout card and a crew pick slot), whose words its press reaches too (ADR-0039);
// a waiting Set out shows why it waits in the same tip, on a press as well.

import { useEffect, useId, useState, type CSSProperties, type MouseEvent, type ReactNode } from 'react'

import type { Piece, Trait } from '../api/types'
import { uiArt } from '../art'
import type { FocusRef } from './carriedFocus'
import { listed } from './names'
import { Cut, ExchangeArrows, GiftPic, ItemPic } from './paper'

interface PickProps {
  /** The cue shown on hover and focus: what pressing does (Choose who, Change stance, Exchange,
   * Read), or, on a bare icon, what it holds (a carrier's name). */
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
  /** Details shown below it on hover and keyboard focus (`TipWords`), and a screen reader's
   * description of it; its press reaches the same words. */
  tip?: ReactNode
}

/** A tip's words: a name, then its words, then a cost where it has one, each on its own line, with
 * a space between them for the description a screen reader hears. */
export function TipWords({ name, words, cost }: { name: string; words?: string; cost?: string }) {
  return (
    <>
      <span className="tip-nm">{name}</span>{' '}
      {words && <span className="tip-t">{words}</span>}{' '}
      {cost && (
        <span className="tip-c">
          <span className="lab">Cost</span> {cost}
        </span>
      )}
    </>
  )
}

/** A pick's button: named by its cue and what it holds, described by its tip, opening its picker
 * on itself, and aria-disabled, opening nothing, while the server answers. */
function PickButton({
  cue,
  label,
  className,
  style,
  busy,
  onOpen,
  tip,
  children,
}: {
  cue: string
  label: string
  className: string
  style?: CSSProperties
  busy?: boolean
  onOpen: (anchor: HTMLElement) => void
  tip?: ReactNode
  children: ReactNode
}) {
  const tipId = useId()
  return (
    <button
      type="button"
      className={className}
      data-cue={cue}
      aria-label={`${cue}: ${label}`}
      aria-describedby={tip ? tipId : undefined}
      aria-haspopup="dialog"
      aria-disabled={busy || undefined}
      style={style}
      onClick={(event) => {
        if (!busy) onOpen(event.currentTarget)
      }}
    >
      {children}
      {/* the tip, hidden from a screen reader, which hears it as the button's description */}
      {tip && (
        <span className="tip" id={tipId} aria-hidden="true">
          {tip}
        </span>
      )}
    </button>
  )
}

/** The clickable chip: a pinned paper chip with a terracotta chevron. */
export function Pick({ cue, label, className = '', rot = 0, before, children, onOpen, busy, tip }: PickProps) {
  const chip = (
    <span className="chip">
      <span className="pp">{children}</span>
      <i className="pin" aria-hidden="true" />
      <i className="chev" aria-hidden="true" />
    </span>
  )
  const style = { '--rot': `${rot}deg` }
  // A placard that opens nothing shows no tip either: no press would reach its words.
  if (onOpen === null) {
    return (
      <span className={`pick still ${className}`} style={style}>
        {before}
        {chip}
      </span>
    )
  }
  return (
    <PickButton
      cue={cue}
      label={label}
      className={`pick ${className}`}
      style={style}
      busy={busy}
      onOpen={onOpen}
      tip={tip}
    >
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

/** A member's gift on a loadout card or a crew pick slot above a compact book, drawn as its
 * picture alone: hover and keyboard focus show its tip (its name, what it gives and what it
 * costs), and pressing it opens the same in the page's reading (ADR-0028, ADR-0039). It changes
 * nothing, so it is never busy and opens while a threshold is told. Drawn only for a gift with a
 * picture. */
export function GiftBadge({
  trait,
  member,
  onOpen,
}: {
  trait: Trait
  /** Whose gift it is, for its accessible name: "Camel-Tongue: gift of Halima". */
  member: string
  onOpen: (anchor: HTMLElement) => void
}) {
  return (
    <PickButton
      cue={trait.name}
      label={`gift of ${member}`}
      className="pick gift-badge"
      onOpen={onOpen}
      tip={<TipWords name={trait.name} words={trait.gift} cost={trait.cost} />}
    >
      <GiftPic trait={trait.id} />
    </PickButton>
  )
}

/** A piece's tip: its name, then its description; the same wherever an item, a rite or a custom
 * shows its details on hover (a loadout card's item chip, a crew pick slot's item, the rite and
 * custom slots). */
export function PieceTip({ piece }: { piece: Piece }) {
  return <TipWords name={piece.name} words={piece.description} />
}

/** The item a member brings, under their tag on a crew pick slot, drawn as its picture and its
 * name: hover and keyboard focus show its tip (`PieceTip`), and pressing it opens the same words in
 * the page's reading. It changes nothing, so it is never busy. */
export function ItemBadge({
  item,
  member,
  onOpen,
}: {
  item: Piece
  /** Who brings it, for its accessible name: "Copper Camel Bell: brought by Halima". */
  member: string
  onOpen: (anchor: HTMLElement) => void
}) {
  return (
    <PickButton
      cue={item.name}
      label={`brought by ${member}`}
      className="pick slot-item"
      onOpen={onOpen}
      tip={<PieceTip piece={item} />}
    >
      <ItemPic item={item.id} />
      <span>{item.name}</span>
    </PickButton>
  )
}

/** A member's gifts gathered on one bare-icon pick, where a row of gift badges would cover a small
 * bust (a compact book's loadout card and crew pick slot, crew/CardGifts.tsx): the picture of one
 * gift on its blob, backed by a second blob where they have more than one. Its cue tag says
 * *Gifts*, and pressing it opens every gift in the page's reading (ADR-0028). It changes nothing,
 * so it is never busy and opens while a threshold is told. */
export function GiftsMarkBadge({
  face,
  more,
  gifts,
  member,
  className = '',
  onOpen,
}: {
  /** The trait id of the gift whose picture it shows. */
  face: string
  /** How many more gifts it holds beyond its face; above none, the back blob says so. */
  more: number
  /** Every gift's name, for its accessible name: "Gifts: Halima's Camel-Tongue and Few Words". */
  gifts: string[]
  member: string
  className?: string
  onOpen: (anchor: HTMLElement) => void
}) {
  return (
    <PickButton cue="Gifts" label={`${member}'s ${listed(gifts)}`} className={`pick gifts-mark ${className}`} onOpen={onOpen}>
      {more > 0 && <i className="gm-back" aria-hidden="true" />}
      <GiftPic trait={face} />
    </PickButton>
  )
}

/** A carrier's bust on an item's slip, a bare-icon pick: hover and keyboard focus name them in the
 * cue tag, and pressing it opens their reading in the page's popover (ADR-0028). It changes
 * nothing, so it is never busy. */
export function CarrierBadge({
  name,
  item,
  children,
  onOpen,
}: {
  name: string
  /** What they carry, for its accessible name: "Halima: carries Copper Camel Bell". */
  item: string
  /** The bust. */
  children: ReactNode
  onOpen: (anchor: HTMLElement) => void
}) {
  return (
    <PickButton cue={name} label={`carries ${item}`} className="pick carrier" onOpen={onOpen}>
      {children}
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

interface RestActionButtonProps {
  title: string
  /** What it costs, and why it is not offered where it is not: "an item · nobody wounded". */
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

/** How long a press on a waiting Set out shows why it waits. */
const TOLD_MS = 4000

/** The grandest action: the picture of the caravan setting off, the picture the button, over a
 * small terracotta caption that names it. It waits, faded, while the server answers, saying
 * nothing, and while given a reason, which it says in a tip on hover, keyboard focus or a press
 * (gone on blur or a few seconds after the last press), and which a screen reader hears as its
 * description. */
export function SetOut({
  children,
  busy,
  why,
  onClick,
}: {
  children: ReactNode
  /** The server is answering: it waits a moment, with no tip. */
  busy: boolean
  /** Why it waits, or null where it may set out: *Choose who steps forward*, *Pick three more*. */
  why: string | null
  onClick: () => void
}) {
  const tipId = useId()
  // the presses since the tip last went, 0 while it is hidden: each press starts its time afresh
  const [presses, setPresses] = useState(0)
  const told = presses > 0
  const disabled = busy || why !== null
  const reason = busy ? null : why
  useEffect(() => {
    if (presses === 0) return
    const timer = setTimeout(() => setPresses(0), TOLD_MS)
    return () => clearTimeout(timer)
  }, [presses])
  return (
    <button
      type="button"
      className={`setout ${told && reason !== null ? 'told' : ''}`}
      aria-disabled={disabled || undefined}
      aria-describedby={reason === null ? undefined : tipId}
      onBlur={() => setPresses(0)}
      onClick={() => {
        if (!disabled) onClick()
        else if (reason !== null) setPresses((n) => n + 1)
      }}
    >
      {/* the picture and its caption fade together while it waits; the tip does not */}
      <span className="so-face">
        <img className="so-pic" src={uiArt.setOut} alt="" draggable={false} />
        <span className="so-cap">
          <span>{children}</span>
        </span>
      </span>
      {reason !== null && (
        <span className="tip" id={tipId} aria-hidden="true">
          {reason}
        </span>
      )}
    </button>
  )
}

type TicketProps = {
  children: ReactNode
  className?: string
  /** A callback ref on the ticket's element, such as one that keeps focus as tickets give way
   * (book/carriedFocus.ts). */
  ref?: FocusRef
  /** Where given, the ticket's paper gives a small lift every few seconds once it has waited a
   * while untouched (book.css's `.nudge`), counted afresh whenever this key changes, as the
   * reader's progress does; the ticket itself, and focus on it, stay as they are. */
  nudge?: string
} & (
  | { href: string; onClick?: undefined; disabled?: undefined }
  | { href?: undefined; onClick: (anchor: HTMLElement) => void; disabled?: boolean }
)

/** A plain action: one ochre ticket, notched left and pointed right; a link for a turn of the
 * page, a button for anything else. */
export function Ticket(props: TicketProps) {
  const { children, className = '', ref, nudge } = props
  // the paper, drawn afresh with each nudge key so its waiting starts over
  const paper = (
    <span key={nudge} className={nudge === undefined ? undefined : 'nudge'}>
      {children}
    </span>
  )
  if (props.href !== undefined) {
    return (
      <a className={`plain ${className}`} href={props.href} ref={ref}>
        {paper}
      </a>
    )
  }
  const { onClick, disabled } = props
  return (
    <button
      type="button"
      ref={ref}
      className={`plain ${className}`}
      aria-disabled={disabled || undefined}
      onClick={(event: MouseEvent<HTMLButtonElement>) => {
        if (!disabled) onClick(event.currentTarget)
      }}
    >
      {paper}
    </button>
  )
}
