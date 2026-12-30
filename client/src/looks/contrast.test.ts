// Whether a look's words can be read: its grounds.css says of every paper what lies on it, and each of those
// inks must have 4.5 to 1 on that paper, the dashes round what has the focus 3 to 1. Every look with such a
// file is measured, in the colours of each world that wears it, as the world's client.json has them. The paper
// look has none and is not held to it: its labels on the page have 3.6.

import { describe, expect, it } from 'vitest'

import shared from '../book/book.css?raw'

/** The looks not measured. A new one belongs here only by decision, not for want of a grounds.css. */
const NOT_MEASURED = ['paper']

/** The folder's name in a path given from here: `./poster/grounds.css`. */
const folderOf = (path: string) => path.split('/')[1]!
const LOOKS = Object.keys(import.meta.glob('./*/index.ts')).map(folderOf)
const STATED = Object.entries(import.meta.glob<string>('./*/grounds.css', { query: '?raw', import: 'default', eager: true })).map(
  ([path, css]) => ({ look: folderOf(path), css }),
)

interface Worn {
  title: string
  look: string
  colours: Readonly<Record<string, string>>
}
const WORLDS = Object.values(import.meta.glob<Worn>('../../../worlds/*/generated/client.json', { import: 'book', eager: true }))

const INKS = ['--ink', '--ink-soft', '--ink-note', '--ink-accent']
const NAMES = [...INKS, '--ring']

interface Block {
  selector: string
  set: Map<string, string>
}

/** The blocks of a stylesheet in order, those inside a query too, whose own line is left out. */
function blocksOf(css: string): Block[] {
  const bare = css.replace(/\/\*.*?\*\//gs, '')
  return [...bare.matchAll(/([^{};]+)\{([^{}]*)\}/g)].map(([, selector, body]) => ({
    selector: selector!.trim(),
    set: new Map([...body!.matchAll(/([\w-]+)\s*:\s*([^;]+)/g)].map(([, name, value]) => [name!, value!.trim()])),
  }))
}

type Rgb = [number, number, number]

/** The colours of a page: what `:root` says, the shared styles' first and the look's over them, and the ten of
 * the world. */
interface Paint {
  root: ReadonlyMap<string, string>
  palette: Readonly<Record<string, string>>
}

/** The colour `value` comes to in a block that sets `own`. */
function colour(value: string, own: ReadonlyMap<string, string>, paint: Paint): Rgb {
  const mix = /^color-mix\(in srgb, (.+?) (\d+)%, (.+)\)$/.exec(value)
  if (mix) {
    const [one, other] = [colour(mix[1]!, own, paint), colour(mix[3]!, own, paint)]
    const share = Number(mix[2]) / 100
    return one.map((part, i) => part * share + other[i]! * (1 - share)) as Rgb
  }
  const name = /^var\((--[\w-]+)\)$/.exec(value)?.[1]
  if (name !== undefined) {
    const set = own.get(name) ?? paint.root.get(name) ?? paint.palette[name.replace('--color-', '')]
    return colour(set ?? `${name}, which nothing sets`, own, paint)
  }
  const hex = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(value)
  if (!hex) throw new Error(`no colour this test can read: ${value}`)
  return hex.slice(1).map((part) => parseInt(part, 16)) as Rgb
}

function luminance(rgb: Rgb): number {
  const [r, g, b] = rgb.map((part) => {
    const share = part / 255
    return share <= 0.04045 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!
}

function contrast(one: Rgb, other: Rgb): number {
  const [light, dark] = [luminance(one), luminance(other)].sort((a, b) => b - a)
  return (light! + 0.05) / (dark! + 0.05)
}

/** The inks of a block that fall short on `paper`, each with what it has. */
function tooFaint({ set }: Block, paper: string, paint: Paint): string[] {
  return NAMES.flatMap((name) => {
    const has = contrast(colour(`var(${name})`, set, paint), colour(paper, set, paint))
    return has >= (name === '--ring' ? 3 : 4.5) ? [] : [`${name} ${has.toFixed(2)}`]
  })
}

describe('the measuring', () => {
  it('has the two ends of the scale right', () => {
    expect(contrast([0, 0, 0], [255, 255, 255])).toBeCloseTo(21)
    expect(contrast([255, 255, 255], [255, 255, 255])).toBe(1)
  })

  it('leaves out no look by accident, neither for want of a grounds.css nor of a world that wears it', () => {
    const measured = STATED.map(({ look }) => look)
    expect(LOOKS.filter((look) => !measured.includes(look))).toEqual(NOT_MEASURED)
    expect(measured.filter((look) => !WORLDS.some((world) => world.look === look))).toEqual([])
  })
})

describe.each(STATED)('the $look look', ({ look, css }) => {
  const blocks = blocksOf(css)
  const grounds = blocks.filter(({ set }) => set.has('--ground'))
  const root = new Map([...blocksOf(shared), ...blocks].filter(({ selector }) => selector === ':root').flatMap(({ set }) => [...set]))

  it('says for every paper what each kind of word on it is written in', () => {
    expect(grounds.length).toBeGreaterThan(5)
    for (const { selector, set } of grounds) {
      expect({ selector, set: NAMES.filter((name) => set.has(name)) }).toEqual({ selector, set: NAMES })
      // Or the words would keep the colour they had on the paper around this one.
      expect({ selector, color: set.get('color') }).toEqual({ selector, color: 'var(--ink)' })
    }
  })

  it('paints every paper in the colour its words are measured on, itself or by its ::before', () => {
    const papersIn = (some: Block[]) => some.flatMap(({ selector }) => selector.split(',').map((one) => one.trim()))
    const painted = papersIn(blocks.filter(({ set }) => set.get('background-color') === 'var(--ground)'))
    const bare = papersIn(grounds).filter((paper) => !painted.includes(paper) && !painted.includes(`${paper}::before`))
    expect(bare).toEqual([])
  })

  describe.each(WORLDS.filter((world) => world.look === look))('in the colours of $title', ({ colours: palette }) => {
    const paint = { root, palette }

    it('writes in what can be read on that paper', () => {
      const faint = grounds.map((block) => [block.selector, tooFaint(block, 'var(--ground)', paint)] as const)
      expect(faint.filter(([, names]) => names.length > 0)).toEqual([])
    })

    it('writes on the page in what can be read in its beam of light too, where it has one', () => {
      const page = grounds.find(({ selector }) => selector === '.page')!
      expect(page.set.has('--beam') ? tooFaint(page, 'var(--beam)', paint) : []).toEqual([])
    })
  })
})
