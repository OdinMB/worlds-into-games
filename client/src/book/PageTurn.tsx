// Turning from one spread to the next, as the style kit's prototype turns its pages ("Router and
// page turn"). The component owns the spread on show. A new frame key starts a turn: the next
// pages wait underneath, the outgoing page stays on its side, and the leaf (four hinged strips,
// each face a window on a copy of a page) swings over the spine and lands, shaded as it goes;
// then the outgoing page and the leaf are dropped. Under reduced motion the next pages fade in
// over the old instead. A key that changes mid-turn turns after, from what is then shown; a new
// value under the same key (a choice made, a beat arriving) redraws in place. It tells its caller
// when a turn starts, and what lies open once no turn is under way. The turn's numbers are
// book/turn.ts's.

import {
  useEffect,
  useEffectEvent,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type ReactNode,
  type RefObject,
} from 'react'

import { PageModeContext, type PageMode } from './pageMode'
import { castOpacity, castScale, settled, shade, TURN, turnFrames } from './turn'

export interface Frame<T> {
  key: string
  value: T
}

export interface SpreadPages {
  left: ReactNode
  right: ReactNode
}

interface Turn<T> {
  id: number
  from: Frame<T>
  forward: boolean
  reduced: boolean
}

interface State<T> {
  shown: Frame<T>
  turn: Turn<T> | null
  turns: number
}

const REDUCED = '(prefers-reduced-motion: reduce)'

function subscribeMotion(change: () => void): () => void {
  const query = window.matchMedia(REDUCED)
  query.addEventListener('change', change)
  return () => query.removeEventListener('change', change)
}

function reducedMotion(): boolean {
  return window.matchMedia(REDUCED).matches
}

function inMode(mode: PageMode, key: string, page: ReactNode) {
  return (
    <PageModeContext.Provider key={key} value={mode}>
      {page}
    </PageModeContext.Provider>
  )
}

/** One face of one strip: a window on a copy of a page, offset by `off`, a share of the page. */
function Face({ side, off, back, page }: { side: string; off: number; back: boolean; page: ReactNode }) {
  return (
    <div className={`face ${back ? 'rev' : 'front'}`}>
      <div className="sheet" style={{ left: `calc(var(--lw) * ${-off} + 1px)` }}>
        <div className={`lpaper ${side}`}>
          <i className="paper" />
        </div>
        <PageModeContext.Provider value="copy">{page}</PageModeContext.Provider>
      </div>
      <div className="dark" />
      <div className="lite" />
    </div>
  )
}

/** The leaf's strips from strip `k` out, each nested in the one before. */
function Strips({
  k,
  start,
  forward,
  front,
  back,
}: {
  k: number
  start: number
  forward: boolean
  front: ReactNode
  back: ReactNode
}): ReactNode {
  if (k >= TURN.strips.length) return null
  const w = TURN.strips[k]
  // where this strip starts, from the leaf's left edge, as a share of the page
  const a = forward ? start : 1 - start - w
  const left =
    k === 0
      ? forward
        ? '0px'
        : `calc(var(--lw) * ${1 - w})`
      : forward
        ? '100%'
        : `calc(var(--lw) * ${-w})`
  return (
    <div className="strip" style={{ width: `calc(var(--lw) * ${w})`, left }}>
      <Face side={forward ? 'r' : 'l'} off={a} back={false} page={front} />
      <Face side={forward ? 'l' : 'r'} off={1 - a - w} back page={back} />
      <Strips k={k + 1} start={start + w} forward={forward} front={front} back={back} />
    </div>
  )
}

const OPTIONS: KeyframeAnimationOptions = { duration: TURN.ms, easing: 'linear', fill: 'forwards' }

/** Plays the leaf and its shadows; resolves once the spine strip has landed. */
function playLeaf(leaf: HTMLElement, casts: HTMLElement[], forward: boolean): {
  done: Promise<void>
  cancel: () => void
} {
  const frames = turnFrames()
  const sign = forward ? -1 : 1
  const strips = [...leaf.querySelectorAll<HTMLElement>('.strip')]
  const animations: Animation[] = []
  const play = (element: Element | undefined, keyframes: Keyframe[]) => {
    if (element) animations.push(element.animate(keyframes, OPTIONS))
  }
  strips.forEach((strip, k) => {
    play(
      strip,
      frames.map((f) => ({ offset: f.t, transform: `rotateY(${(sign * f.rot[k]).toFixed(2)}deg)` })),
    )
    const [front, back] = strip.children
    for (const [face, side] of [
      [front, 'front'],
      [back, 'back'],
    ] as const) {
      const shading = frames.map((f) => shade(f.abs[k], side))
      play(
        face?.children[1],
        frames.map((f, i) => ({ offset: f.t, opacity: shading[i].dark.toFixed(3) })),
      )
      play(
        face?.children[2],
        frames.map((f, i) => ({ offset: f.t, opacity: shading[i].lite.toFixed(3) })),
      )
    }
  })
  const [castFrom, castTo] = casts
  for (const [cast, side] of [
    [castFrom, 'from'],
    [castTo, 'to'],
  ] as const) {
    play(
      cast,
      frames.map((f) => ({
        offset: f.t,
        opacity: castOpacity(f, side).toFixed(3),
        transform: `scaleX(${castScale(f, side).toFixed(3)})`,
      })),
    )
  }
  return {
    done: animations.length > 0 ? settled(animations[0], TURN.ms) : Promise.resolve(),
    cancel: () => animations.forEach((animation) => animation.cancel()),
  }
}

function focusIn(pages: RefObject<HTMLDivElement | null>): boolean {
  const active = document.activeElement
  return active === null || active === document.body || (pages.current?.contains(active) ?? false)
}

export function PageTurn<T>({
  frameKey,
  value,
  forward,
  render,
  onTurn,
  onLanded,
}: {
  frameKey: string
  value: T
  /** Whether the book turns forward from one frame to the next (else back). */
  forward: (from: Frame<T>, to: Frame<T>) => boolean
  /** The two pages of a frame's spread. */
  render: (frame: Frame<T>) => SpreadPages
  /** Called as each turn starts, the reduced-motion fade included. */
  onTurn?: () => void
  /** Called with each value that comes to lie open: at once in place, else once its turn has landed.
   * A spread left before its turn landed is passed over. May be called again with the same value. */
  onLanded?: (value: T) => void
}) {
  const reduced = useSyncExternalStore(subscribeMotion, reducedMotion)
  const [state, setState] = useState<State<T>>(() => ({
    shown: { key: frameKey, value },
    turn: null,
    turns: 0,
  }))
  const pages = useRef<HTMLDivElement>(null)
  const leaf = useRef<HTMLDivElement>(null)
  const castFrom = useRef<HTMLDivElement>(null)
  const castTo = useRef<HTMLDivElement>(null)
  const fade = useRef<HTMLDivElement>(null)
  // Whether the reader was in the pages when the turn began, so focus follows the turn.
  const follow = useRef(false)
  const landed = useRef<number | null>(null)

  const { shown, turn } = state
  if (turn === null && shown.key !== frameKey) {
    const to = { key: frameKey, value }
    setState({
      shown: to,
      turn: { id: state.turns + 1, from: shown, forward: forward(shown, to), reduced },
      turns: state.turns + 1,
    })
  } else if (shown.key === frameKey && shown.value !== value) {
    setState({ ...state, shown: { key: frameKey, value } })
  }

  const turnId = turn?.id ?? null
  useLayoutEffect(() => {
    if (turn === null) return
    follow.current = focusIn(pages)
    let live = true
    const element = turn.reduced ? fade.current : leaf.current
    const played =
      element === null
        ? { done: Promise.resolve(), cancel: () => {} }
        : turn.reduced
          ? (() => {
              const animation = element.animate([{ opacity: 0 }, { opacity: 1 }], {
                duration: TURN.fadeMs,
                easing: 'ease-out',
              })
              return { done: settled(animation, TURN.fadeMs), cancel: () => animation.cancel() }
            })()
          : playLeaf(
              element,
              [castFrom.current, castTo.current].filter((c): c is HTMLDivElement => c !== null),
              turn.forward,
            )
    played.done.then(() => {
      if (!live) return
      landed.current = turn.id
      setState((current) => (current.turn?.id === turn.id ? { ...current, turn: null } : current))
    })
    return () => {
      live = false
      played.cancel()
    }
    // The turn object is fixed for its id.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [turnId])

  const turnStarted = useEffectEvent(() => onTurn?.())
  useEffect(() => {
    if (turnId !== null) turnStarted()
  }, [turnId])

  const liesOpen = useEffectEvent((open: T) => onLanded?.(open))
  useEffect(() => {
    if (turnId === null) liesOpen(shown.value)
  }, [turnId, shown.value])

  // Once a turn has landed, focus goes to the new spread's heading if the reader was in the pages.
  useLayoutEffect(() => {
    if (turnId !== null || landed.current === null) return
    landed.current = null
    if (!follow.current) return
    pages.current?.querySelector<HTMLElement>('[data-start]')?.focus({ preventScroll: true })
  }, [turnId])

  // The open pages are always the first child, so a page that stays on show keeps its place.
  const next = render(shown)
  const lKey = `${shown.key}:l`
  const rKey = `${shown.key}:r`
  if (turn === null) {
    return (
      <>
        <div className="pages" ref={pages}>
          {inMode('live', lKey, next.left)}
          {inMode('live', rKey, next.right)}
        </div>
      </>
    )
  }

  const old = render(turn.from)
  const oKey = (side: string) => `${turn.from.key}:${side}`
  if (turn.reduced) {
    return (
      <>
        <div className="pages" ref={pages}>
          {inMode('still', oKey('l'), old.left)}
          {inMode('still', oKey('r'), old.right)}
        </div>
        <div className="xfade" ref={fade}>
          {inMode('still', lKey, next.left)}
          {inMode('still', rKey, next.right)}
        </div>
      </>
    )
  }

  // Forward, the old right page lifts and lands on the left, the next left page on its back;
  // back, the old left page lifts and lands on the right.
  const fwd = turn.forward
  return (
    <>
      <div className="pages" ref={pages}>
        {fwd ? inMode('still', oKey('l'), old.left) : inMode('still', lKey, next.left)}
        {fwd ? inMode('still', rKey, next.right) : inMode('still', oKey('r'), old.right)}
      </div>
      <div className={`cast ${fwd ? 'r' : 'l'}`} ref={castFrom} />
      <div className={`cast ${fwd ? 'l' : 'r'}`} ref={castTo} />
      <div className={`leaf ${fwd ? 'fwd' : 'back'}`} ref={leaf}>
        <Strips
          k={0}
          start={0}
          forward={fwd}
          front={fwd ? old.right : old.left}
          back={fwd ? next.left : next.right}
        />
      </div>
    </>
  )
}
