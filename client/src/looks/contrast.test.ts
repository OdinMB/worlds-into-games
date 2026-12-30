// Whether the poster's words can be read: grounds.css says of every paper what lies on it, and each of those
// inks must have 4.5 to 1 on that paper, the dashes round what has the focus 3 to 1. The colours are a poster
// world's, as its client.json has them. The paper look is not held to it: its labels on the page have 3.6.

import { describe, expect, it } from 'vitest'

import heist from '../../../worlds/long_weekend/generated/client.json'
import shared from '../book/book.css?raw'
import grounds from './poster/grounds.css?raw'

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

const BLOCKS = blocksOf(grounds)
const GROUNDS = BLOCKS.filter(({ set }) => set.has('--ground'))
/** What `:root` says, the shared styles' first and the look's over them. */
const ROOT = new Map([...blocksOf(shared), ...BLOCKS].filter(({ selector }) => selector === ':root').flatMap(({ set }) => [...set]))

type Rgb = [number, number, number]

/** The colour `value` comes to in a block that sets `own`. */
function colour(value: string, own: Map<string, string>): Rgb {
  const mix = /^color-mix\(in srgb, (.+?) (\d+)%, (.+)\)$/.exec(value)
  if (mix) {
    const [one, other] = [colour(mix[1]!, own), colour(mix[3]!, own)]
    const share = Number(mix[2]) / 100
    return one.map((part, i) => part * share + other[i]! * (1 - share)) as Rgb
  }
  const name = /^var\((--[\w-]+)\)$/.exec(value)?.[1]
  if (name !== undefined) {
    const palette = (heist.book.colours as Record<string, string>)[name.replace('--color-', '')]
    return colour(own.get(name) ?? ROOT.get(name) ?? palette ?? `${name}, which nothing sets`, own)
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
function tooFaint({ set }: Block, paper: string): string[] {
  return NAMES.flatMap((name) => {
    const has = contrast(colour(`var(${name})`, set), colour(paper, set))
    return has >= (name === '--ring' ? 3 : 4.5) ? [] : [`${name} ${has.toFixed(2)}`]
  })
}

describe('the poster', () => {
  it('has the two ends of the scale right', () => {
    expect(contrast([0, 0, 0], [255, 255, 255])).toBeCloseTo(21)
    expect(contrast([255, 255, 255], [255, 255, 255])).toBe(1)
  })

  it('says for every paper what each kind of word on it is written in', () => {
    expect(GROUNDS.length).toBeGreaterThan(5)
    for (const { selector, set } of GROUNDS) {
      expect({ selector, set: NAMES.filter((name) => set.has(name)) }).toEqual({ selector, set: NAMES })
      // Or the words would keep the colour they had on the paper around this one.
      expect({ selector, color: set.get('color') }).toEqual({ selector, color: 'var(--ink)' })
    }
  })

  it('paints every paper in the colour its words are measured on, itself or by its ::before', () => {
    const papersIn = (blocks: Block[]) => blocks.flatMap(({ selector }) => selector.split(',').map((one) => one.trim()))
    const painted = papersIn(BLOCKS.filter(({ set }) => set.get('background-color') === 'var(--ground)'))
    const bare = papersIn(GROUNDS).filter((paper) => !painted.includes(paper) && !painted.includes(`${paper}::before`))
    expect(bare).toEqual([])
  })

  it('writes in what can be read on that paper', () => {
    const faint = GROUNDS.map((block) => [block.selector, tooFaint(block, 'var(--ground)')] as const)
    expect(faint.filter(([, names]) => names.length > 0)).toEqual([])
  })

  it('writes on the page in what can be read in its beam of light too', () => {
    const page = GROUNDS.find(({ selector }) => selector === '.page')!
    expect(tooFaint(page, 'var(--beam)')).toEqual([])
  })
})
