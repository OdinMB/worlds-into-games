// The book's shell, as the style kit's prototype draws it (prototypes/wings.html, the body): the
// cover, the two page beds, the gutter, the bookmark tabs slot and the SVG filters the cut-outs
// and the road use; and the page every spread fills, with its curtain swags, a running head where
// it has one, and its foot's tickets and action; the book prints no page numbers. A page that is
// not live (held still under a turning leaf, or a copy on the leaf) takes no input; a copy is
// hidden from assistive technology too, as the prototype's clones are.

import type { ReactNode } from 'react'

import { usePageMode } from './pageMode'
import { Slip } from './paper'

export function Book({ tabs, children }: { tabs?: ReactNode; children: ReactNode }) {
  return (
    <>
      <svg width="0" height="0" style={{ position: 'absolute' }} aria-hidden="true" focusable="false">
        <defs>
          {/* trims the soft halo baked around each cut-out to a crisp paper edge */}
          <filter
            id="cut"
            colorInterpolationFilters="sRGB"
            x="-2%"
            y="-2%"
            width="104%"
            height="104%"
          >
            <feComponentTransfer>
              <feFuncA type="linear" slope="3.5" intercept="-2.3" />
            </feComponentTransfer>
          </filter>
          {/* a hand-cut wobble for the road; its region in the road's own units, as the road
              without a fork is a flat line, with no height for a share of it to cover */}
          <filter
            id="rough"
            filterUnits="userSpaceOnUse"
            x="-20"
            y="-20"
            width="1040"
            height="140"
          >
            <feTurbulence type="fractalNoise" baseFrequency=".035 .3" numOctaves={2} seed={7} />
            <feDisplacementMap in="SourceGraphic" scale={3} />
          </filter>
        </defs>
      </svg>
      <div className="wrap">
        <div className="book">
          <div className="bk">
            <div className="cover" />
            {tabs}
            <div className="bed l">
              <i className="s2" />
              <div className="sw">
                <i className="s1" />
              </div>
              <div className="pw">
                <i className="paper" />
              </div>
            </div>
            <div className="bed r">
              <i className="s2" />
              <div className="sw">
                <i className="s1" />
              </div>
              <div className="pw">
                <i className="paper" />
              </div>
            </div>
            <div className="gutter" />
            {children}
          </div>
        </div>
      </div>
    </>
  )
}

/** The curtain swags at the outer edge of every page. */
function Wings() {
  return (
    <>
      <div className="wing w1">
        <i />
      </div>
      <div className="wing w2">
        <i />
      </div>
    </>
  )
}

export type Side = 'l' | 'r'

interface PageProps {
  side: Side
  /** The spread's look, as the prototype's view classes: challenge, turn, roster, crew, items,
   * rites, history, end, pick. */
  view: string
  className?: string
  /** The running head, on the step, told and crew pages only. */
  head?: string
  /** What stands in the page's wings besides the swags (the crew waiting offstage). */
  wings?: ReactNode
  /** The action at the foot's right: Set out, Read on, a turn of the page. */
  foot?: ReactNode
  /** A ticket at the foot's left. */
  back?: ReactNode
  /** The server's words for an action it refused, pinned at the foot. */
  problems?: string[]
  children: ReactNode
}

export function Page({
  side,
  view,
  className = '',
  head,
  wings,
  foot,
  back,
  problems,
  children,
}: PageProps) {
  const mode = usePageMode()
  const copy = mode === 'copy'
  return (
    <section
      className={`page ${side} v-${view} ${className}`}
      aria-label={copy ? undefined : side === 'l' ? 'Left page' : 'Right page'}
      aria-hidden={copy || undefined}
      inert={mode !== 'live'}
    >
      <Wings />
      {wings}
      {head !== undefined && <div className="rh">{head}</div>}
      {children}
      {problems && <Slip problems={problems} />}
      {(foot || back) && (
        <div className="foot">
          {back}
          {foot}
        </div>
      )}
    </section>
  )
}
