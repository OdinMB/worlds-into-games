// Paper to cut the stand-ins from (world/standIns.tsx): sheets with a torn edge and a few fibres, each lit
// from the upper left and throwing a small shadow on the sheets under it, as in the book's pictures. The
// colours are the book's own by name, so they follow a world's. Everything here is opaque but the shadows
// and the fibres, which lie on paper: the book's `#cut` filter trims off whatever is not.

import { fibres, tear } from './torn'

/** A colour of the book (book.css), by its name there. */
export type Paper = 'umber' | 'mid' | 'far' | 'sky' | 'ochre' | 'terra' | 'kraft' | 'soot' | 'pale'

/** A paper as it is, or a lighter or a darker tone of it. */
export type Light = 'lit' | 'dim' | null

/** The dark papers grow lighter towards ochre, which keeps them warm; the pale ones towards the palest. */
const PALE: ReadonlySet<Paper> = new Set(['sky', 'ochre', 'kraft', 'pale'])

function tone(paper: Paper, light: Light): string {
  if (light === null) return `var(--${paper})`
  const towards = light === 'dim' ? 'soot' : PALE.has(paper) ? 'pale' : 'ochre'
  return `color-mix(in srgb, var(--${paper}) 75%, var(--${towards}))`
}

/** The torn rim of a paper, where its pale core shows. */
function rim(paper: Paper): string {
  return `color-mix(in srgb, var(--${paper}) 60%, var(--pale))`
}

const SHADOW = 'rgba(30, 18, 8, .3)'

/** How far a shadow falls to the right, for a sheet lying `lift` over what is under it. */
const aside = (lift: number) => Math.round(lift * 0.6)

/** A sheet cut to the outline `d` and pasted on, `lift` over what is under it. */
export function Sheet({ d, paper, light = null, lift = 9 }: { d: string; paper: Paper; light?: Light; lift?: number }) {
  const edge = tear(d)
  return (
    <>
      <path d={edge} transform={`translate(${aside(lift)} ${lift})`} style={{ fill: SHADOW }} />
      <path d={edge} style={{ fill: rim(paper) }} />
      <path d={edge} transform="translate(3 4)" style={{ fill: tone(paper, light) }} />
      <path d={fibres(d)} style={{ fill: 'none', stroke: rim(paper), strokeWidth: 2.5, strokeLinecap: 'round', opacity: 0.45 }} />
    </>
  )
}

/** A strip of paper laid along the line `d`, `lift` over what is under it. */
export function Strip({ d, paper, width, lift = 9 }: { d: string; paper: Paper; width: number; lift?: number }) {
  return (
    <>
      <path d={d} transform={`translate(${aside(lift)} ${lift})`} style={{ fill: 'none', stroke: SHADOW, strokeWidth: width }} />
      <path d={d} style={{ fill: 'none', stroke: rim(paper), strokeWidth: width }} />
      <path d={d} transform="translate(2 4)" style={{ fill: 'none', stroke: tone(paper, null), strokeWidth: width - 5 }} />
    </>
  )
}

/** A piece too small for a torn edge or a shadow. */
export function Snip({ d, paper }: { d: string; paper: Paper }) {
  return <path d={d} style={{ fill: tone(paper, null) }} />
}
