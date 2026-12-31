// Holds the site to what its pages promise: what the browser stores, where anything is loaded from,
// that the address and the email stand nowhere in plain text, that the legal pages are there and linked,
// the credit the statistics service asks for, and the files the overview says a setting has. The files are read as text through Vite, since the client's types know no `node:fs`.

import { describe, expect, it } from 'vitest'

import imprint from '../../imprint/index.html?raw'
import overview from '../../index.html?raw'
import playPage from '../../play/index.html?raw'
import privacy from '../../privacy/index.html?raw'
import { playHead } from '../../world/head'
import { buildFor, GAMES, PUBLIC_HOST } from '../../world/site'
import { runKey } from '../api/ownRun'
import { book } from '../world/world'
import { plain } from './plain'

/** The game's page with Salt Caravan's head, all of whose files are there. */
const head = playHead(book, { ico: true, png: 192, touch: true, share: true }, buildFor({}))
const game = playPage.replace(/<!--.*?-->/, () => head.join('\n'))

const sitePages = { overview, imprint, privacy }
const pages = { ...sitePages, game }
const everyFile = import.meta.glob<string>('/src/**/*.{ts,tsx,css}', { query: '?raw', import: 'default', eager: true })
const sources = Object.entries(everyFile).filter(([path]) => !/\.test\.tsx?$/.test(path) && !path.startsWith('/src/testing/'))

function found(text: string, pattern: RegExp): string[] {
  return [...text.matchAll(pattern)].map((match) => match[1] ?? match[0])
}

/** The keys a file writes to the browser's storage, read from its calls of `writeStored` (storage.ts): a text,
 * a constant of the file that holds one, or a run's key, which each of the site's games has. A key given in
 * any other way, or `writeStored` used without a call this can see, is an error, so that none is missed. */
function keysWritten([path, text]: [string, string]): string[] {
  const calls = found(text, /\bwriteStored\(\s*([^,]*?)\s*,/g)
  const uses = found(text, /\bwriteStored\b/g).length - found(text, /^import\s*\{[^}]*\bwriteStored\b(?!\s+as\b)[^}]*\}/gm).length
  if (calls.length === 0 || calls.length !== uses) throw new Error(`${path}: writeStored is used in a way this test cannot read`)
  return calls.flatMap((key) => {
    if (key === 'runKey(world)') return GAMES.map(({ world }) => runKey(world))
    const written = /^\w+$/.test(key) ? new RegExp(`^(?:export )?const ${key} = (.+)$`, 'm').exec(text)?.[1] : key
    const literal = /^'([^']+)'$/.exec(written ?? '')?.[1]
    if (literal === undefined) throw new Error(`${path}: which key is ${key}?`)
    return [literal]
  })
}

describe('the privacy page', () => {
  it('names every key the browser keeps, whatever it is called, and no other', () => {
    const writers = sources.filter(([path, text]) => path !== '/src/storage.ts' && text.includes('writeStored'))
    const kept = writers.flatMap(keysWritten)
    expect(kept).not.toEqual([])
    expect(new Set(found(privacy, /<code>([^<]+)<\/code>/g))).toEqual(new Set(kept))
  })

  it('would miss no key: one of any name is found, and one that cannot be read is an error', () => {
    const from = "import { readStored, writeStored } from '../storage'\n"
    expect(keysWritten(['a.ts', `${from}writeStored('volume', '3')`])).toEqual(['volume'])
    expect(keysWritten(['a.ts', `${from}const LAST = 'last seen'\nwriteStored(LAST, now)\nwriteStored('b', null)`])).toEqual(['last seen', 'b'])
    for (const unread of ['writeStored(`${name}.x`, now)', 'writeStored(LAST, now)', 'const keep = writeStored', "keep('x', now)"]) {
      expect(() => keysWritten(['a.ts', from + unread]), unread).toThrow('a.ts')
    }
    expect(() => keysWritten(['a.ts', "import { writeStored as keep } from '../storage'\nkeep('x', now)"])).toThrow('a.ts')
  })

  it('is right that nothing is kept another way: only one file touches the browser’s storage, and none a cookie', () => {
    const keepers = sources.filter(([, text]) => /localStorage|sessionStorage|indexedDB|document\.cookie/.test(text.replace(/^\s*(\/\/|\*|\/\*).*$/gm, '')))
    expect(keepers.map(([path]) => path)).toEqual(['/src/storage.ts'])
    // And that file writes only what it is given, under no key of its own.
    const storage = everyFile['/src/storage.ts']!
    expect(found(storage, /\bsetItem\b.*/g)).toEqual(['setItem(key, value)'])
    expect(found(storage, /\bwriteStored\b/g)).toHaveLength(1)
  })
})

describe('what the site loads', () => {
  /** The page without its comments, its plain links and its own address, which load nothing by
   * themselves. */
  const loading = (html: string) =>
    html.replace(/<!--.*?-->|<a\s[^>]*>|<link rel="canonical"[^>]*>/gs, '').replaceAll(`https://${PUBLIC_HOST}/`, '/')

  it.each(Object.entries(pages))('comes from our own site on the %s page', (_, html) => {
    const loaded = found(loading(html), /\s(?:src|srcset|href|data|poster|action)="([^"]*)"/g)
    expect(loaded.length).toBeGreaterThan(0)
    expect(loaded.filter((address) => !/^\/(?!\/)/.test(address))).toEqual([])
    expect(found(loading(html), /(?:https?:)?\/\/[\w-]+\.[\w.-]+/g)).toEqual([])
  })

  it('comes from our own site in every style and script, but for the script that counts visits', () => {
    const elsewhere = sources.flatMap(([path, text]) =>
      found(text, /(?:https?:)?\/\/[\w-]+\.[\w.-]+[^\s'"`)]*/g).map((address) => `${path}: ${address}`),
    )
    // The name of SVG's elements, which nobody fetches.
    expect(elsewhere.filter((line) => !line.endsWith(': http://www.w3.org/2000/svg'))).toEqual([
      '/src/analytics.ts: https://scripts.simpleanalyticscdn.com/latest.js',
    ])
  })
})

describe('the address and the email', () => {
  const encoded = Object.values(pages).flatMap((html) => found(html, /data-[cm]="([^"]+)"/g))
  // Each line as a whole, and the street's name and the postal code alone.
  const parts = encoded.flatMap((value) => plain(value).split(', '))
  const secrets = new Set(parts.flatMap((part) => [part, ...part.split(' ').filter((word) => /^\d{5}$|^\p{L}{10,}$/u.test(word))]))

  it('stand encoded in both legal pages', () => {
    expect(found(imprint, /data-c="([^"]+)"/g)).toHaveLength(4)
    expect(found(privacy, /data-c="([^"]+)"/g)).toHaveLength(1)
    for (const page of [imprint, privacy]) expect(plain(found(page, /data-m="([^"]+)"/g)[0]!)).toMatch(/^\S+@\S+\.\S+$/)
  })

  /** Whether `text` shows a part of either, inside a tag or across tags and line breaks. */
  function shows(text: string): boolean {
    const whole = text.toLowerCase()
    const read = whole.replace(/<[^>]*>|&nbsp;/g, ' ').replace(/\s+/g, ' ')
    return [...secrets].some((secret) => [whole, read].some((form) => form.includes(secret.toLowerCase())))
  }

  it('stand nowhere in plain text', () => {
    const texts = [...Object.entries(pages), ...Object.entries(everyFile)]
    expect(texts.filter(([, text]) => shows(text)).map(([path]) => path)).toEqual([])
  })

  it('would be found, each part of them', () => {
    expect(secrets.size).toBeGreaterThanOrEqual(5)
    for (const secret of secrets) {
      expect(shows(`<p>${secret.toUpperCase()}</p>`)).toBe(true)
      expect(shows(`<p>${secret.replace(' ', '<br />\n  ')}</p>`)).toBe(true)
    }
  })
})

describe('the legal pages', () => {
  it.each(Object.entries(sitePages))('are linked from the %s page', (_, html) => {
    expect(html).toContain('href="/imprint/"')
    expect(html).toContain('href="/privacy/"')
  })

  it('end in the same footer as the overview, which is written out in each', () => {
    const footers = Object.values(sitePages).map((html) => found(html, /<footer class="foot">.*?<\/footer>/gs))
    expect(footers[0]).toHaveLength(1)
    for (const footer of footers) expect(footer).toEqual(footers[0])
  })

  it('are linked in the game, from the Settings page and from the gear where there is none', () => {
    const links = everyFile['/src/settings/SiteLinks.tsx']
    expect(links).toContain("'/imprint/'")
    expect(links).toContain("'/privacy/'")
    expect(everyFile['/src/settings/SettingsSpread.tsx']).toContain('<SiteLinks />')
    expect(everyFile['/src/settings/GearButton.tsx']).toContain('<SiteLinks />')
  })

  it.each(Object.entries(sitePages))(
    'carry the credit of the statistics service on the %s page, as its free plan asks',
    (_, html) => {
      expect(html).toMatch(/href="https:\/\/www\.simpleanalytics\.com\/\?utm_source=%PUBLIC_HOST%&amp;utm_content=badge" target="_blank" rel="noopener" referrerpolicy="origin"/)
    },
  )

  it('have the site’s host put into that credit by the build', () => {
    expect(import.meta.env.PUBLIC_HOST).toBe(PUBLIC_HOST)
    expect(PUBLIC_HOST).toMatch(/^[\w-]+(\.[\w-]+)+$/)
  })

  it('and the site’s games take the host from one place, not from their worlds', () => {
    expect(book.host).toBeNull()
  })
})

describe('a shared link', () => {
  const files = Object.keys(import.meta.glob(['/public/*', '@world/pictures/*.*']))
  const shared = [
    { path: '/', html: overview, host: '%PUBLIC_HOST%', picture: '/og.jpg', file: '/public/og.jpg' },
    { path: '/play/', html: game, host: PUBLIC_HOST, picture: '/world/share.jpg', file: '/pictures/share.jpg' },
  ]

  it.each(shared)('to $path shows a title, words and our picture at its full address', ({ path, html, host, picture, file }) => {
    const said = new Map([...html.matchAll(/<meta (?:property|name)="([^"]+)" content="([^"]+)"/g)].map((match) => [match[1], match[2]]))
    for (const name of ['description', 'og:title', 'og:description', 'og:image:alt']) expect(said.get(name), name).toBeTruthy()
    expect(said.get('og:url')).toBe(`https://${host}${path}`)
    expect(html).toContain(`<link rel="canonical" href="https://${host}${path}" />`)
    expect(said.get('og:image')).toBe(`https://${host}${picture}`)
    expect(files.filter((name) => name.endsWith(file))).toHaveLength(1)
  })
})

describe('a screen reader', () => {
  it.each(Object.entries(sitePages))('is led down the headings of the %s page without a skipped level', (_, html) => {
    const levels = found(html, /<h([1-6])[\s>]/g).map(Number)
    expect(levels[0]).toBe(1)
    const skips = levels.flatMap((level, i) => (i > 0 && level > levels[i - 1]! + 1 ? [`${i}: h${levels[i - 1]} to h${level}`] : []))
    expect(skips).toEqual([])
  })
})

describe('the overview', () => {
  it('names, as examples, only files a world really has', () => {
    // What the tools write into the folder is no file an author writes.
    const files = Object.keys(import.meta.glob(['../../../worlds/salt_caravan/**', '!**/generated/**', '!**/prompts.md']))
    const real = new Set(files.map((path) => path.split('/salt_caravan/')[1]!.replace(/\/.*/, '/')))
    const listed = found(overview, /^ {2}([\w.]+\/?) +<i>/gm)
    expect(listed.length).toBeGreaterThan(0)
    expect(listed.filter((file) => !real.has(file))).toEqual([])
  })
})
