// What a build holds, read from the folder it writes (ADR-0065): with two games on the site, each has its
// own world only; a game alone has nothing of the owner's site. Real builds, so this takes a while.

import { createHash } from 'node:crypto'
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { buildAll } from '../build.mjs'
import { PUBLIC_HOST } from './site'

const WORLDS = resolve(import.meta.dirname, '../../worlds')
const SALT_CARAVAN = { world: 'salt_caravan', path: '/play/' }
const HEIST = { world: 'long_weekend', path: '/long-weekend/' }
const A_WHILE = 240_000

/** The words of Salt Caravan's in a text, which no other world's may have, and its crew's names;
 * server/tests/world_support.py and src/testing/ownWords.ts look for the same words. The one exception is
 * where every game of a browser keeps the two settings they share. */
function saltCaravansOwn(text: string): string[] {
  const rest = text.replace(/\bsalt-caravan\.(?:pace|sound)\b/g, '')
  const crew = clientFile(SALT_CARAVAN.world).catalogue.crew.map(({ name }) => name)
  return [
    ...(rest.match(/.{0,30}(?:caravan|camel|desert|salt|oas[ie]s).{0,30}/gi) ?? []),
    ...(rest.match(new RegExp(`.{0,30}\\b(?:${crew.join('|')})\\b.{0,30}`, 'g')) ?? []),
  ]
}

/** A folder's files by their addresses, such as `/play/index.html`. */
type Files = ReadonlyMap<string, Buffer>

function filesIn(folder: string): Files {
  const paths = readdirSync(folder, { recursive: true, encoding: 'utf-8' }).filter((path) => statSync(join(folder, path)).isFile())
  return new Map(paths.map((path) => [`/${path.replaceAll('\\', '/')}`, readFileSync(join(folder, path))]))
}

const under = (files: Files, base: string): Files => new Map([...files].filter(([path]) => path.startsWith(base)))
const without = (files: Files, base: string): Files => new Map([...files].filter(([path]) => !path.startsWith(base)))

/** The words in the pages, scripts and styles, with what JavaScript escapes in a text written out. */
const read = (files: Files): string =>
  [...files]
    .filter(([path]) => /\.(html|js|css)$/.test(path))
    .map(([, data]) => data.toString('utf-8').replace(/\\+(["'`])/g, '$1'))
    .join('\n')

/** The game's styles, in the order the browser reads them. */
const styles = (files: Files): string =>
  [...files]
    .filter(([path]) => path.endsWith('.css'))
    .map(([, data]) => data.toString('utf-8'))
    .join('\n')

/** The files of a world's own folder, its pictures and sounds. */
const media = (world: string): Files => {
  const files = filesIn(join(WORLDS, world))
  return new Map([...files].filter(([path]) => /^\/(pictures|sounds)\//.test(path)))
}

const print = (data: Buffer) => createHash('sha256').update(data).digest('hex')

/** The files of `files` that are, byte for byte, one of `others`. */
function shared(files: Files, others: Files): string[] {
  const prints = new Set([...others.values()].map(print))
  return [...files].filter(([, data]) => prints.has(print(data))).map(([path]) => path)
}

interface ClientFile {
  catalogue: { crew: { name: string }[] }
  words: unknown
  book: { title: string; colours: Record<string, string> }
}

const clientFile = (world: string): ClientFile =>
  JSON.parse(readFileSync(join(WORLDS, world, 'generated', 'client.json'), 'utf-8')) as ClientFile

function texts(value: unknown): string[] {
  if (typeof value === 'string') return [value]
  return value !== null && typeof value === 'object' ? Object.values(value).flatMap(texts) : []
}

/** What a player reads of a world and of no other, long enough not to be a word of the code's. */
function sentences(world: string, other: string): string[] {
  const read = (name: string) => [clientFile(name).catalogue, clientFile(name).words].flatMap(texts)
  const others = new Set(read(other))
  return [...new Set(read(world))].filter((text) => text.length > 20 && text.includes(' ') && !others.has(text))
}

const OF_SALT_CARAVAN = sentences(SALT_CARAVAN.world, HEIST.world)
const OF_THE_HEIST = sentences(HEIST.world, SALT_CARAVAN.world)
const found = (text: string, wanted: string[]) => wanted.filter((one) => text.includes(one))

/** The addresses in the pages, styles and scripts of `files` that no file of `all` answers. */
function broken(files: Files, all: Files): string[] {
  return [...files].flatMap(([path, data]) => {
    if (!/\.(html|js|css)$/.test(path)) return []
    // What begins with `../` is no address but a file's name in the repository, by which a world's are found.
    const named = data.toString('utf-8').matchAll(/["'`(=](\.?\/[\w./-]+\.(?:js|css|html|webp|png|svg|jpg|ico|mp3|woff2?))\b/g)
    const addresses = [...named].map((match) => new URL(match[1]!, `http://site${path}`).pathname)
    return addresses.filter((address) => !all.has(address)).map((address) => `${path}: ${address}`)
  })
}

let folder: string

/** Builds as `npm run build` does with this `SETTING` in the shell. */
function built(name: string, setting: string): Files {
  const out = join(folder, name)
  vi.stubEnv('SETTING', setting)
  try {
    buildAll([SALT_CARAVAN, HEIST], out, 'warn')
  } finally {
    vi.unstubAllEnvs()
  }
  return filesIn(out)
}

beforeAll(() => {
  folder = mkdtempSync(join(tmpdir(), 'build-'))
})

afterAll(() => {
  // A virus scanner may still hold a file just written.
  rmSync(folder, { recursive: true, force: true, maxRetries: 5 })
})

describe('the site with two games', () => {
  let all: Files
  let heist: Files
  // Salt Caravan's game, without the overview, which may show both.
  let first: Files

  beforeAll(() => {
    all = built('site', '')
    heist = under(all, HEIST.path)
    first = without(without(without(all, HEIST.path), '/index.html'), '/overview/')
  }, A_WHILE)

  it('has each game’s page at its own address, and the site’s pages once', () => {
    const pages = [...all.keys()].filter((path) => path.endsWith('.html')).sort()
    expect(pages).toEqual(['/imprint/index.html', '/index.html', '/long-weekend/index.html', '/play/index.html', '/privacy/index.html'])
  })

  it('has everything the pages, styles and scripts of each game name', () => {
    expect(broken(all, all)).toEqual([])
    // None of the heist's is taken from the other game's folder.
    expect(broken(heist, heist)).toEqual([])
    // An address that leads nowhere would be found.
    expect(broken(heist, new Map())).not.toEqual([])
  })

  it('gives the heist its own head and address, and the site’s legal links', () => {
    const page = heist.get('/long-weekend/index.html')!.toString('utf-8')
    expect(page).toContain(`<title>${clientFile(HEIST.world).book.title}</title>`)
    expect(page).toContain(`<link rel="canonical" href="https://${PUBLIC_HOST}/long-weekend/" />`)
    for (const link of ['/imprint/', '/privacy/']) expect(read(heist)).toContain(link)
  })

  it('has the picture a shared link to each game shows', () => {
    for (const { path } of [SALT_CARAVAN, HEIST]) {
      const page = all.get(`${path}index.html`)!.toString('utf-8')
      const [, picture] = /<meta property="og:image" content="([^"]+)"/.exec(page) ?? []
      expect(picture, path).toMatch(new RegExp(`^https://${PUBLIC_HOST}/`))
      expect([...all.keys()]).toContain(new URL(picture!).pathname)
    }
  })

  it('holds in each game that game’s texts, and none of the other’s', () => {
    // The first of each pair says that a text of a world would be found.
    expect(OF_THE_HEIST.length).toBeGreaterThan(50)
    expect(found(read(heist), OF_THE_HEIST)).toEqual(OF_THE_HEIST)
    expect(found(read(heist), OF_SALT_CARAVAN)).toEqual([])
    expect(OF_SALT_CARAVAN.length).toBeGreaterThan(50)
    expect(found(read(first), OF_SALT_CARAVAN)).toEqual(OF_SALT_CARAVAN)
    expect(found(read(first), OF_THE_HEIST)).toEqual([])
    expect(saltCaravansOwn(first.get('/play/index.html')!.toString('utf-8'))).not.toEqual([])
    expect(saltCaravansOwn(read(heist))).toEqual([])
  })

  it('holds in each game that game’s pictures and sounds, and none of the other’s', () => {
    expect(shared(first, media(SALT_CARAVAN.world)).length).toBeGreaterThan(50)
    expect(shared(heist, media(SALT_CARAVAN.world))).toEqual([])
    expect(shared(first, media(HEIST.world))).toEqual([])
  })

  it('colours the heist’s page alone in the heist’s colours', () => {
    const colours = Object.values(clientFile(HEIST.world).book.colours)
    expect(colours).toHaveLength(10)
    const page = heist.get('/long-weekend/index.html')!.toString('utf-8')
    expect(colours.filter((colour) => !page.includes(colour))).toEqual([])
    expect(colours.filter((colour) => read(first).toLowerCase().includes(colour))).toEqual([])
    // Neither has shades of paper mixed for it: the one has no colours of its own, the other is a poster.
    for (const game of [page, first.get('/play/index.html')!.toString('utf-8')]) expect(game).not.toContain('data-own-colours')
  })

  it('takes into each game the look its world names, with its fonts, and nothing of the other', () => {
    const fonts = (files: Files) => [...files.keys()].filter((path) => path.endsWith('.woff2')).map((path) => path.split('/').at(-1)!)
    const ofPaper = /im-fell/
    const ofPoster = /spectral|staatliches/
    // The first of each pair says that a font of the look would be found, the last what only its styles have.
    expect(fonts(first).filter((font) => ofPaper.test(font))).not.toEqual([])
    expect(fonts(first).filter((font) => ofPoster.test(font))).toEqual([])
    expect(fonts(heist).filter((font) => ofPoster.test(font))).not.toEqual([])
    expect(fonts(heist).filter((font) => ofPaper.test(font))).toEqual([])
    expect(styles(heist)).toMatch(/--ground/)
    expect(styles(first)).not.toMatch(/--ground/)
  })

  it('has the poster’s rules after the last spread’s, so that they win', () => {
    // One of each spread's own.
    const spreads = ['.lineup', '.pick-grid', '.articles', '.prep-row', '.cq-slot', '.rest-acts', '.mk', '.reread', '.snd-row']
    const css = styles(heist)
    const last = spreads.map((name) => css.indexOf(`${name}{`))
    expect(last.filter((at) => at < 0)).toEqual([])
    expect(css.indexOf('--ground')).toBeGreaterThan(Math.max(...last))
  })

  it('asks no other host for a font or a style', () => {
    for (const files of [first, heist]) {
      const text = [...files].filter(([path]) => /\.(html|css)$/.test(path)).map(([, data]) => data.toString('utf-8')).join('\n')
      expect(text.match(/(?:url\(|@import |<link rel="(?:stylesheet|preload|preconnect)"[^>]*href=)["']?(?:https?:)?\/\/[^"') >]+/g)).toBeNull()
    }
  })
})

describe('the heist alone', () => {
  let alone: Files

  beforeAll(() => {
    alone = built('alone', HEIST.world)
  }, A_WHILE)

  it('is two pages, the first leading to the game, with everything they name', () => {
    const pages = [...alone.keys()].filter((path) => path.endsWith('.html')).sort()
    expect(pages).toEqual(['/index.html', '/play/index.html'])
    expect(alone.get('/index.html')!.toString('utf-8')).toContain('url=/play/')
    expect(broken(alone, alone)).toEqual([])
  })

  it('has nothing of the owner’s site: no page, picture, legal link, host or visit count', () => {
    const site = resolve(import.meta.dirname, '../public')
    expect(existsSync(site)).toBe(true)
    // The overview shows copies of some of the world's own pictures: those are the game's by right.
    const own = shared(alone, media(HEIST.world))
    expect(shared(alone, filesIn(site)).filter((path) => !own.includes(path))).toEqual([])
    expect(read(alone).match(/\/imprint\/|\/privacy\/|onrender\.com|simpleanalytics/g)).toBeNull()
  })

  it('is a site by its own name', () => {
    const page = alone.get('/play/index.html')!.toString('utf-8')
    expect(page).toContain('<meta property="og:site_name" content="The Long Weekend" />')
  })

  it('has nothing of Salt Caravan’s', () => {
    expect(found(read(alone), OF_THE_HEIST)).toEqual(OF_THE_HEIST)
    expect(found(read(alone), OF_SALT_CARAVAN)).toEqual([])
    expect(saltCaravansOwn(read(alone))).toEqual([])
    expect(shared(alone, media(SALT_CARAVAN.world))).toEqual([])
  })
})
