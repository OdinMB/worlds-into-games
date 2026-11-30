// The book's paper pieces, which draw and do nothing: placards, the title cartouche, the stage's
// set pieces, cut-outs, a crew figure on its pool of light, the empty niche of a slot nobody
// fills, the consequence card and the quiet
// slip of a step that ended with none, a step spread's ribbon bookmarks, the lanterns of
// a resting place's actions left, a member's standing icon (a wound), the tapping hand on a step's
// Go on and Read on, and the exchange arrows, a
// piece's picture (or the glyph for one with no picture yet), a gift's picture, a member's
// portrait in a picker, and the slip a refusal is written on. Markup and class names as the style
// kit's prototype (prototypes/wings.html, "Small markup helpers").

import type { CSSProperties, ReactNode } from 'react'

import type { Consequence } from '../api/types'
import { artOf, crewArt, itemArt, traitArt, uiArt } from '../art'
import { cardinal, consequenceLabel, ordinal, type Flag } from './names'

interface PlacardProps {
  className?: string
  rot?: number
  /** The deckle outline, by name (pa, pb, pc, cart, ...). */
  dk?: string
  backed?: boolean
  /** The backing sheet's colour, a CSS colour or var(). */
  back?: string
  children: ReactNode
}

/** A torn sand placard pasted slightly askew; `backed` adds a sheet behind. */
export function Placard({ className = '', rot, dk, backed, back, children }: PlacardProps) {
  const style: CSSProperties = {}
  if (rot !== undefined) style['--rot'] = `${rot}deg`
  if (dk !== undefined) style['--dk'] = `var(--dk-${dk})`
  if (back !== undefined) style['--back'] = back
  return (
    <div className={`placard ${backed ? 'backed' : ''} ${className}`} style={style}>
      <div className="pp">{children}</div>
    </div>
  )
}

/** A spread's title on its pointed cartouche, backed in umber. */
export function Cartouche({ children }: { children: ReactNode }) {
  return (
    <div className="placard backed ttl">
      <div className="pp cart">{children}</div>
    </div>
  )
}

/** A cut-out picture: free-standing, its halo trimmed by the #cut filter. */
export function Cut({ src, alt = '', className = '' }: { src: string; alt?: string; className?: string }) {
  return <img className={`cut ${className}`} src={src} alt={alt} draggable={false} />
}

/** A cut-paper set piece: sky, dunes, floor, lip, a pool of light, the moon. */
export function Piece({ className }: { className: string }) {
  return (
    <div className={`pc ${className}`}>
      <i />
    </div>
  )
}

/** The toy-theatre stage: sky, far dunes (and middle ones), floor, the arch, then the scene's
 * cut-outs, then the lip of the stage. */
export function Stage({
  className,
  mid = false,
  children,
}: {
  className: string
  mid?: boolean
  children?: ReactNode
}) {
  return (
    <div className={`stage ${className}`}>
      <Piece className="sky cx" />
      <Piece className="dfar cx" />
      {mid && <Piece className="dmid cx" />}
      <Piece className="floor" />
      <Cut src={uiArt.arch} className="arch cx" />
      {children}
      <Piece className="lip" />
    </div>
  )
}

/** A crew figure with a pool of light under the feet. */
export function FigBox({
  src,
  alt,
  className = '',
}: {
  src: string | undefined
  alt: string
  className?: string
}) {
  return (
    <span className={`fig-box ${className}`}>
      <span className="pc pool">
        <i />
      </span>
      {src && <img className="cut" src={src} alt={alt} draggable={false} />}
    </span>
  )
}

/** A slot nobody fills: a recessed cut-paper niche in a card's figure box, with no words. */
export function EmptyNiche() {
  return (
    <span className="fig-box">
      <span className="hole">
        <i />
        <i />
        <i />
      </span>
    </span>
  )
}

/** A tied cloth bundle in cut paper: the picture of an item that has none yet. */
export function Glyph({ className = '' }: { className?: string }) {
  return (
    <span className={`ipic glyph ${className}`} aria-hidden="true">
      <svg viewBox="0 0 100 100">
        <path d="M22 86 C 10 70 14 46 34 40 L 66 40 C 86 46 90 70 78 86 Z" fill="#E2B57A" stroke="#7A4E26" strokeWidth="3.5" />
        <path d="M34 40 C 28 27 40 18 50 31 C 60 18 72 27 66 40 Z" fill="#EFDDBC" stroke="#7A4E26" strokeWidth="3" />
        <path d="M30 63 Q 50 72 72 61" fill="none" stroke="#C99A55" strokeWidth="2.5" />
        <path d="M31 42 Q 50 50 69 42" fill="none" stroke="#B4532A" strokeWidth="5" strokeLinecap="round" />
        <path d="M48 46 L 40 60 M 53 46 L 61 58" stroke="#B4532A" strokeWidth="3.5" strokeLinecap="round" />
      </svg>
    </span>
  )
}

/** A piece's picture (an item, a rite, a custom): its cut-out, or the bundle glyph while it has
 * none. */
export function Pic({ src, className = '' }: { src: string | undefined; className?: string }) {
  if (src === undefined) return <Glyph className={className} />
  return <img className={`ipic ${className}`} src={src} alt="" draggable={false} />
}

/** An item's picture, by its id. */
export function ItemPic({ item, className = '' }: { item: string; className?: string }) {
  return <Pic src={artOf(itemArt, item)} className={className} />
}

/** A gift's picture, by its trait id, or nothing where it has none: never the bundle glyph, which
 * means an item. */
export function GiftPic({ trait, className = '' }: { trait: string; className?: string }) {
  const src = artOf(traitArt, trait)
  if (src === undefined) return null
  return <img className={`ipic gpic ${className}`} src={src} alt="" draggable={false} />
}

/** A member's portrait, by crew id, as a picker option shows it, or nothing where they have none. */
export function CrewPic({ member, className = '' }: { member: string; className?: string }) {
  const src = artOf(crewArt, member)
  if (src === undefined) return null
  return <img className={`ipic ${className}`} src={src} alt="" draggable={false} />
}

const SPRIG_LEAVES: [number, number, number][] = [
  [22, 45, -30],
  [36, 41, -30],
  [50, 36, -28],
  [64, 30, -26],
  [78, 24, -24],
  [92, 18, -22],
  [104, 12, -20],
]

function Sprig() {
  return (
    <svg className="sprig" viewBox="0 0 120 60" aria-hidden="true">
      <path d="M4 50 C 34 42 70 30 116 8" fill="none" stroke="#5A3A24" strokeWidth="3" />
      {SPRIG_LEAVES.map(([x, y, r], i) => (
        <g key={x}>
          <ellipse cx={x} cy={y - 7} rx="7" ry="3.2" transform={`rotate(${r - 35} ${x} ${y - 7})`} fill={i % 2 ? '#6F6B3C' : '#8C8A55'} />
          <ellipse cx={x + 3} cy={y + 6} rx="7" ry="3.2" transform={`rotate(${r + 40} ${x + 3} ${y + 6})`} fill={i % 2 ? '#8C8A55' : '#6F6B3C'} />
        </g>
      ))}
      <circle cx="114" cy="9" r="4" fill="#E2B57A" stroke="#7A4E26" strokeWidth="1.5" />
    </svg>
  )
}

/** A step's consequence: its kind shown by paper (pale with a sprig, torn umber, torn soot with a
 * seal), then Gained or Lost and the story's words, and whom it fell on. */
export function ConsequenceCard({
  consequence,
  target,
}: {
  consequence: Consequence
  target: string | null
}) {
  const kind = consequence.kind === 'gained' ? 'good' : consequence.grave ? 'grave' : 'bad'
  return (
    <div className={`conseq ${kind}`}>
      {kind === 'good' && <Sprig />}
      <div className="pp">
        <p className="read">
          <span className={`lab ${consequence.kind === 'gained' ? 'gain' : 'loss'}`}>
            {consequenceLabel(consequence.kind)}
          </span>{' '}
          {consequence.name}
          {target && ` (${target})`}
        </p>
      </div>
    </div>
  )
}

/** What a step that ended with no consequence says, on its card and to a screen reader. */
export const QUIET = 'Nothing was gained or lost.'

/** A step that ended with no consequence, said on plain sand paper with no sprig or seal. */
export function QuietCard() {
  return (
    <div className="conseq quiet">
      <div className="pp">
        <p className="read">{QUIET}</p>
      </div>
    </div>
  )
}

/** One lit lantern per action left at a resting place, then one spent lantern per action taken:
 * the count shown only in pictures, and in the accessible name. */
export function Lanterns({ slots, left }: { slots: number; left: number }) {
  const lanterns = [
    ...Array<string>(Math.max(0, left)).fill('lit'),
    ...Array<string>(Math.max(0, slots - left)).fill('spent'),
  ]
  return (
    <div className="lanterns" role="img" aria-label={`${left} of ${slots} actions left`}>
      {lanterns.map((state, i) => (
        <span key={i} className={`lant ${state}`}>
          <Cut src={uiArt.lantern} />
        </span>
      ))}
    </div>
  )
}

/** The step counter on a step spread: one ribbon bookmark per step of the threshold, hung from the
 * top of the right page by the fold, a step passed short, the step being read long, a step to come
 * short and pale. The count is in pictures only and in the accessible name ("The second step of
 * three"). */
export function StepRibbons({ n, of }: { n: number; of: number }) {
  return (
    <div className="ribbons" role="img" aria-label={`The ${ordinal(n).toLowerCase()} step of ${cardinal(of).toLowerCase()}`}>
      {Array.from({ length: of }, (_, i) => {
        const step = i + 1
        return <i key={step} className={step < n ? 'past' : step === n ? 'now' : 'ahead'} />
      })}
    </div>
  )
}

/** A small icon for how a member stands: a cut-paper bandage for the wounded. Decoration only:
 * the words beside it say the same. */
export function FlagIcon({ flag }: { flag: Flag }) {
  switch (flag) {
    case 'wounded':
      return (
        <span className="flag-ic">
          <svg viewBox="0 0 100 100" aria-hidden="true">
            <g transform="rotate(-35 50 50)">
              <path d="M13 37 C 8 44 8 56 13 63 L 87 62 C 92 55 92 45 87 38 Z" fill="#EFDDBC" stroke="#7A4E26" strokeWidth="4" />
              <path d="M37 37 L 63 38 L 62 62 L 38 63 Z" fill="#E2B57A" stroke="#7A4E26" strokeWidth="3" />
              <path d="M50 43 V 57 M 43 50 H 57" stroke="#B4532A" strokeWidth="5" strokeLinecap="round" />
            </g>
          </svg>
        </span>
      )
  }
}

/** A member's standing icons together, the same on a loadout card, in the Crew lineup and header
 * and in the who-picker; nothing for none. Hidden from a screen reader: the words beside them say
 * the same (`flagWords`, the lineup's status, the who-picker's line). */
export function Flags({ flags, className = '' }: { flags: Flag[]; className?: string }) {
  if (flags.length === 0) return null
  return (
    <span className={`flags ${className}`} aria-hidden="true">
      {flags.map((flag) => (
        <FlagIcon key={flag} flag={flag} />
      ))}
    </span>
  )
}

/** A small cut-paper hand tapping, in terracotta with an umber edge, three short strokes at its
 * fingertip: on a step's *Go on* and *Read on*, since a tap anywhere on the pages does either.
 * Decoration only: the ticket's words say what it does. */
export function TapGlyph() {
  return (
    <svg className="tap" viewBox="0 0 100 100" aria-hidden="true">
      <path d="M50 13 V 3 M 37 17 L 30 10 M 63 17 L 70 10" stroke="#7A4E26" strokeWidth="6" strokeLinecap="round" />
      <path
        d="M43 60 V 30 C 43 21 57 21 57 30 V 52 C 60 47 68 48 69 54 C 72 50 80 52 80 59 C 83 56 90 59 89 66 V 76 C 89 88 80 96 67 96 H 58 C 49 96 43 91 38 84 L 26 67 C 22 61 29 54 35 59 Z"
        fill="#B4532A"
        stroke="#7A4E26"
        strokeWidth="4.5"
        strokeLinejoin="round"
      />
    </svg>
  )
}

/** Two curved cut-paper arrows in terracotta: the exchange of an item. */
export function ExchangeArrows() {
  return (
    <svg className="xarrows" viewBox="0 0 100 100" aria-hidden="true">
      <path d="M20 46 C 24 25 54 15 71 29" fill="none" stroke="#B4532A" strokeWidth="9" strokeLinecap="round" />
      <path d="M61 16 L 82 31 L 59 43 Z" fill="#B4532A" />
      <path d="M80 54 C 76 75 46 85 29 71" fill="none" stroke="#B4532A" strokeWidth="9" strokeLinecap="round" />
      <path d="M39 84 L 18 69 L 41 57 Z" fill="#B4532A" />
    </svg>
  )
}

/** The server's words for an action it refused, on a torn slip pinned at the page's foot. */
export function Slip({ problems }: { problems: string[] }) {
  if (problems.length === 0) return null
  return (
    <div className="slip" role="alert">
      <div className="pp">
        {problems.map((problem) => (
          <p key={problem}>{problem}</p>
        ))}
      </div>
      <i className="pin" aria-hidden="true" />
    </div>
  )
}
