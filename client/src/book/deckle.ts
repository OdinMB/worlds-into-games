// The fixed paper outlines: every deckled edge is a clip-path polygon generated once from a fixed
// seed, so the shapes are the same on every load. A port of the style kit's generators
// (.claude/skills/worlds-into-games-style/prototypes/wings.html, "Deckled cut-paper outlines"),
// with its seeds, followed by the client's own outlines on seeds of their own; all written to
// :root as --dk-<name>.

type Point = [number, number]
type End = 'point' | 'notch' | 'flat'

/** A Park-Miller generator, as the prototype's `R(seed)`. */
function random(seed: number): () => number {
  let s = seed
  return () => {
    s = (s * 16807) % 2147483647
    return (s - 1) / 2147483646
  }
}

function pct(v: number): string {
  return `${Math.round(v * 10) / 10}%`
}

function polygon(points: Point[]): string {
  return `polygon(${points.map(([x, y]) => `${pct(x)} ${pct(y)}`).join(',')})`
}

/** A rectangle, its sides jittered by `[top, right, bottom, left]` per cent. */
function rect(seed: number, a: [number, number, number, number], nx: number, ny: number): string {
  const r = random(seed)
  const pts: Point[] = []
  for (let i = 0; i < nx; i++) pts.push([(i / nx) * 100, r() * a[0]])
  for (let i = 0; i < ny; i++) pts.push([100 - r() * a[1], (i / ny) * 100])
  for (let i = 0; i < nx; i++) pts.push([100 - (i / nx) * 100, 100 - r() * a[2]])
  for (let i = 0; i < ny; i++) pts.push([r() * a[3], 100 - (i / ny) * 100])
  return polygon(pts)
}

/** A long strip with shaped ends. */
function band(seed: number, a: number, n: number, endL: End, endR: End, e: number): string {
  const r = random(seed)
  const pts: Point[] = []
  for (let i = 0; i <= n; i++) pts.push([e + ((100 - 2 * e) * i) / n, r() * a])
  if (endR === 'point') pts.push([100 - e * 0.35, 24], [100, 50], [100 - e * 0.35, 76])
  else if (endR === 'notch') pts.push([100, r() * a], [100 - e, 50], [100, 100 - r() * a])
  else pts.push([100, r() * a], [100, 100 - r() * a])
  for (let i = n; i >= 0; i--) pts.push([e + ((100 - 2 * e) * i) / n, 100 - r() * a])
  if (endL === 'point') pts.push([e * 0.35, 76], [0, 50], [e * 0.35, 24])
  else if (endL === 'notch') pts.push([0, 100 - r() * a], [e, 50], [0, r() * a])
  else pts.push([0, 100 - r() * a], [0, r() * a])
  return polygon(pts)
}

/** An arch: straight sides up to `spring` per cent from the top, then a round head. */
function arch(seed: number, a: number, spring: number): string {
  const r = random(seed)
  const pts: Point[] = [[0, 100]]
  for (let i = 1; i <= 6; i++) pts.push([r() * a, 100 - ((100 - spring) * i) / 6])
  for (let i = 1; i < 24; i++) {
    const t = Math.PI * (1 - i / 24)
    pts.push([50 + 50 * Math.cos(t) + (r() - 0.5) * a, spring - spring * Math.sin(t) + (r() - 0.5) * a])
  }
  for (let i = 0; i < 6; i++) pts.push([100 - r() * a, spring + ((100 - spring) * i) / 6])
  pts.push([100, 100])
  return polygon(pts)
}

/** A curtain: full along the top, its inner edge following `prof(y)`, the share of width covered. */
function curtain(seed: number, prof: (y: number) => number, mirror: boolean): string {
  const r = random(seed)
  const N = 40
  let pts: Point[] = [
    [0, 0],
    [100, 0],
  ]
  for (let i = 1; i <= N; i++) {
    const y = i / N
    pts.push([Math.min(100, prof(y) * 100 + (r() - 0.5) * 2.6), y * 100])
  }
  for (let i = 1; i <= 10; i++) pts.push([prof(1) * 100 * (1 - i / 10), 100 - r() * 1.2])
  if (mirror) pts = pts.map(([x, y]) => [100 - x, y])
  return polygon(pts)
}

function ridge(seed: number, fn: (x: number) => number, n: number): string {
  const r = random(seed)
  const pts: Point[] = []
  for (let i = 0; i <= n; i++) {
    const x = (i / n) * 100
    pts.push([x, fn(x) + (r() - 0.5) * 1.6])
  }
  pts.push([100, 100], [0, 100])
  return polygon(pts)
}

function blob(seed: number, a: number, n: number): string {
  const r = random(seed)
  const pts: Point[] = []
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2
    const k = 50 - r() * a
    pts.push([50 + k * Math.cos(t), 50 + k * Math.sin(t)])
  }
  return polygon(pts)
}

const swagA = (y: number) =>
  y < 0.5 ? 0.4 + 0.6 * Math.pow(1 - 2 * y, 2) : 0.4 + 0.31 * Math.pow((y - 0.5) / 0.5, 1.4)
const swagB = (y: number) =>
  y < 0.55 ? 0.46 + 0.54 * Math.pow(1 - y / 0.55, 2) : 0.46 + 0.37 * Math.pow((y - 0.55) / 0.45, 1.3)
const leg = (y: number) => 0.74 + 0.08 * Math.sin(y * Math.PI * 7) + 0.18 * Math.pow(y, 5)

const STAR =
  'polygon(50% 0.4%,64.6% 14.8%,85.1% 14.9%,85.2% 35.4%,99.5% 50%,85.2% 64.6%,85.3% 85.3%,64.3% 84.6%,50% 99.3%,35.5% 85%,14.9% 85.1%,15.3% 64.4%,0.7% 50%,15% 35.5%,14.9% 14.9%,35.6% 15.3%)'

/** Every outline by name, the same on every call. */
export function deckles(): Record<string, string> {
  return {
    'page-l': rect(11, [0.9, 0, 0.9, 1], 56, 64),
    'page-r': rect(12, [0.9, 1, 0.9, 0], 56, 64),
    pa: rect(21, [2.6, 0.7, 2.6, 0.7], 30, 10),
    pb: rect(22, [2.2, 1, 2.2, 1], 30, 10),
    pc: rect(23, [3.2, 0.8, 3.2, 0.8], 30, 10),
    card: rect(24, [1.3, 1.6, 1.3, 1.6], 26, 26),
    chip: rect(25, [7, 2.2, 7, 2.2], 14, 4),
    chip2: rect(26, [7, 2.2, 7, 2.2], 14, 4),
    pk: rect(27, [1.2, 1.4, 1.2, 1.4], 26, 30),
    tab: rect(28, [5, 4, 0, 4], 10, 5),
    wa: rect(29, [5, 1.4, 5, 1.4], 20, 6),
    wa2: rect(30, [4, 1.2, 4, 1.2], 20, 6),
    torn: rect(35, [6, 2, 6, 2], 36, 12),
    cart: band(31, 3.5, 40, 'point', 'point', 6),
    ticket: band(32, 3.5, 24, 'notch', 'point', 10),
    ribbon: band(33, 4, 30, 'notch', 'notch', 5),
    niche: arch(34, 0.6, 40),
    'wing-a': curtain(36, swagA, false),
    'wing-b': curtain(37, swagB, false),
    'wing-ar': curtain(38, swagA, true),
    'wing-br': curtain(39, swagB, true),
    'leg-l': curtain(40, leg, false),
    'leg-r': curtain(41, leg, true),
    floor: rect(42, [26, 0, 5, 0], 44, 2),
    'dune-a': ridge(43, (x) => 64 - 50 * Math.exp(-Math.pow((x - 32) / 30, 2)), 32),
    'dune-b': ridge(
      44,
      (x) =>
        66 - 46 * Math.exp(-Math.pow((x - 92) / 36, 2)) - 40 * Math.exp(-Math.pow((x + 4) / 26, 2)),
      32,
    ),
    pool: blob(45, 3, 48),
    star: STAR,
    // The client's own outlines, not the prototype's: the same generators on seeds of their own.
    // The gift badges' sand-paper blobs, hand-cut with few points, one per neighbouring badge.
    'gift-a': blob(46, 8, 12),
    'gift-b': blob(47, 7, 14),
    'gift-c': blob(48, 9, 11),
    // The Rest spread's umber backing for its lanterns, a short deckled band.
    'lantern-back': rect(49, [5, 3, 5, 3], 18, 6),
  }
}

/** Writes every outline onto `root` as a --dk-<name> custom property; call once before the
 * first render. */
export function installDeckles(root: HTMLElement): void {
  for (const [name, shape] of Object.entries(deckles())) {
    root.style.setProperty(`--dk-${name}`, shape)
  }
}
