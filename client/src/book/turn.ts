// The page turn's motion and shading, as numbers (the style kit's "Page turn"; the prototype's
// "Router and page turn"). The leaf is four hinged strips, each nested in the one before: the
// spine strip swings 0° to 180° on a soft sine, and the outer strips bend ahead of it while it
// lifts and trail it while it lands. PageTurn.tsx plays these frames.

export const TURN = {
  ms: 900,
  /** Each strip's width, as a share of the page, from the spine out. */
  strips: [0.3, 0.25, 0.23, 0.22],
  /** How much of the bend each strip takes; the spine strip takes none. */
  bend: [0, 0.25, 0.33, 0.42],
  lead: 34,
  trail: 22,
  steps: 36,
  /** The crossfade that replaces the leaf under reduced motion. */
  fadeMs: 260,
} as const

export interface TurnFrame {
  /** Where in the turn, 0 to 1. */
  t: number
  /** Each strip's angle to the strip it hangs from, in degrees. */
  rot: number[]
  /** Each strip's angle to the page. */
  abs: number[]
}

export function turnFrames(): TurnFrame[] {
  const frames: TurnFrame[] = []
  for (let i = 0; i <= TURN.steps; i++) {
    const t = i / TURN.steps
    const base = 90 * (1 - Math.cos(Math.PI * t))
    const b = (t < 0.5 ? TURN.lead : TURN.trail) * Math.sin(2 * Math.PI * t)
    const rot = TURN.bend.map((w, k) => (k ? b * w : base))
    let sum = 0
    const abs = rot.map((r) => (sum += r))
    frames.push({ t, rot, abs })
  }
  return frames
}

const rad = (degrees: number) => (degrees * Math.PI) / 180

/** How dark a face is at this angle to the page: darker as it turns edge-on. */
export function dark(angle: number): number {
  return 0.5 * (1 - Math.cos(rad(Math.min(angle, 90))))
}

/** The sheen where a face catches the light. */
export function lite(angle: number): number {
  return 0.26 * Math.exp(-Math.pow((angle - 38) / 16, 2))
}

/** A strip face's shading at the strip's angle `angle`: the front faces the reader until 90°,
 * the back after. */
export function shade(angle: number, face: 'front' | 'back'): { dark: number; lite: number } {
  if (face === 'front') return { dark: dark(angle), lite: angle < 90 ? lite(angle) : 0 }
  return { dark: dark(180 - angle), lite: angle > 90 ? lite(180 - angle) : 0 }
}

/** How far across a page the leaf's shadow reaches: `1` toward the page it lifts from, `-1`
 * toward the page it lands on; a share of the page. */
export function reach(frame: TurnFrame, sign: 1 | -1): number {
  return frame.abs.reduce(
    (sum, angle, k) => sum + TURN.strips[k] * Math.max(0, sign * Math.cos(rad(angle))),
    0,
  )
}

function leafAngle(frame: TurnFrame): number {
  return frame.abs[0] * 0.4 + frame.abs[frame.abs.length - 1] * 0.6
}

/** The opacity of the shadow on the page the leaf lifts from ('from') or lands on ('to'). */
export function castOpacity(frame: TurnFrame, side: 'from' | 'to'): number {
  const m = leafAngle(frame)
  if (side === 'from') {
    const o = m <= 90 ? Math.sin(rad(m)) * Math.min(1, frame.t * 6) : Math.max(0, 1 - (m - 90) / 45)
    return o * 0.9
  }
  const o = m < 70 ? 0 : Math.sin(rad(m)) * Math.min(1, (m - 70) / 30)
  return o * 0.85
}

/** How wide that shadow is drawn, as a horizontal scale of the page. */
export function castScale(frame: TurnFrame, side: 'from' | 'to'): number {
  return side === 'from'
    ? Math.min(1.04, reach(frame, 1) + 0.14)
    : Math.min(1.04, reach(frame, -1) + 0.16)
}

/** Resolves when the animation ends (or is cancelled), or after its planned length plus 150 ms,
 * whichever comes first, so the book never sticks where animations are paused. */
export function settled(animation: { finished: Promise<unknown> }, ms: number): Promise<void> {
  return new Promise((resolve) => {
    const timer = setTimeout(resolve, ms + 150)
    animation.finished.then(
      () => {
        clearTimeout(timer)
        resolve()
      },
      () => {
        clearTimeout(timer)
        resolve()
      },
    )
  })
}
