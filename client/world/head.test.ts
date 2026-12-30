import { describe, expect, it } from 'vitest'

import { playHead, type HeadBook, type HeadFiles } from './head'
import { buildFor } from './site'

const PLAIN: HeadBook = {
  title: 'The Long Weekend',
  description: null,
  share_description: null,
  share_alt: null,
  host: null,
  look: 'paper',
  colours: {},
}
const NOTHING: HeadFiles = { ico: false, png: null, touch: false, share: false }
const EVERYTHING: HeadFiles = { ico: true, png: 192, touch: true, share: true }

const head = (book: Partial<HeadBook> = {}, files: Partial<HeadFiles> = {}) =>
  playHead({ ...PLAIN, ...book }, { ...NOTHING, ...files }, buildFor({ SETTING: 'long_weekend' }))

describe('the head of the play page', () => {
  it('has every line, in the order Salt Caravan’s was written by hand, where the world has everything', () => {
    const book: HeadBook = {
      title: 'Salt Caravan',
      description: 'Lead a crew across the desert.',
      share_description: 'You choose who steps forward.',
      share_alt: 'A caravan cut from paper',
      host: null,
      look: 'paper',
      colours: {},
    }
    const site = { name: 'Worlds into Games', host: 'caravan.example' }
    expect(playHead(book, EVERYTHING, { ...buildFor({}), site })).toEqual([
      '<link rel="icon" href="/world/icon.ico" sizes="16x16 32x32 48x48" />',
      '<link rel="icon" href="/world/icon.png" type="image/png" sizes="192x192" />',
      '<link rel="apple-touch-icon" href="/world/icon-touch.png" />',
      '<title>Salt Caravan</title>',
      '<meta name="description" content="Lead a crew across the desert." />',
      '<link rel="canonical" href="https://caravan.example/play/" />',
      '<meta name="theme-color" content="#e4cfa9" />',
      '<meta property="og:type" content="website" />',
      '<meta property="og:site_name" content="Worlds into Games" />',
      '<meta property="og:url" content="https://caravan.example/play/" />',
      '<meta property="og:title" content="Salt Caravan" />',
      '<meta property="og:description" content="You choose who steps forward." />',
      '<meta property="og:image" content="https://caravan.example/world/share.jpg" />',
      '<meta property="og:image:width" content="1200" />',
      '<meta property="og:image:height" content="630" />',
      '<meta property="og:image:alt" content="A caravan cut from paper" />',
      '<meta name="twitter:card" content="summary_large_image" />',
    ])
  })

  it('has the addresses of its own folder for a further game of the site, on the site’s host', () => {
    const further = buildFor({ SITE_GAME: '{ "world": "long_weekend", "path": "/long-weekend/" }' })
    const lines = playHead({ ...PLAIN, host: 'elsewhere.example' }, EVERYTHING, further).join('\n')
    const site = `https://${further.site!.host}/long-weekend/`
    expect(lines).toContain(`<link rel="canonical" href="${site}" />`)
    expect(lines).toContain(`<meta property="og:url" content="${site}" />`)
    expect(lines).toContain(`<meta property="og:image" content="${site}world/share.jpg" />`)
    expect(lines).toContain('<link rel="icon" href="/long-weekend/world/icon.ico"')
    expect(lines).toContain('<meta property="og:site_name" content="Worlds into Games" />')
    expect(lines).not.toMatch(/elsewhere|"\/world\/|\/play\//)
  })

  it('gives no address where the world has no host, whatever pictures it has', () => {
    const lines = head({}, EVERYTHING).join('\n')
    expect(lines).not.toMatch(/https?:|canonical|og:url|og:image/)
    expect(lines).toContain('<meta name="twitter:card" content="summary" />')
  })

  it('shows no picture where there is a host and none, and does not describe one', () => {
    const lines = head({ host: 'heist.example', share_alt: 'A van' }).join('\n')
    expect(lines).toContain('<link rel="canonical" href="https://heist.example/play/" />')
    expect(lines).not.toContain('og:image')
  })

  it('names the world as its own site where there is none around it', () => {
    expect(head()).toContain('<meta property="og:site_name" content="The Long Weekend" />')
  })

  it('shares the one description there is, and leaves out what is not there', () => {
    expect(head({ description: 'A van.' })).toContain('<meta property="og:description" content="A van." />')
    expect(head().join('\n')).not.toMatch(/description|null/)
  })

  it('writes a title with a quote, an ampersand and a tag as words', () => {
    const lines = head({ title: 'Fish & "Chips" </title><script>' }).join('\n')
    expect(lines).toContain('<title>Fish &amp; &quot;Chips&quot; &lt;/title&gt;&lt;script&gt;</title>')
    expect(lines).toContain('content="Fish &amp; &quot;Chips&quot; &lt;/title&gt;&lt;script&gt;"')
  })

  it('draws an icon in the world’s colours where the world has none', () => {
    const [icon] = head({ colours: { umber: '#112233' } })
    expect(icon).toMatch(/^<link rel="icon" type="image\/svg\+xml" href="data:image\/svg\+xml,[^"<>]+" \/>$/)
    expect(decodeURIComponent(icon!)).toContain('#112233')
    expect(head({}, { ico: true }).join('\n')).not.toContain('data:')
    expect(head({}, { png: 512 }).join('\n')).not.toContain('data:')
  })

  it('sets the colours the world has, and no others', () => {
    expect(head().join('\n')).not.toContain('<style>')
    const lines = head({ colours: { sand: '#ddeeff', terracotta: '#cc0044' } })
    expect(lines).toContain('<style>:root{--color-sand:#ddeeff;--color-terracotta:#cc0044}</style>')
    expect(lines).toContain('<meta name="theme-color" content="#ddeeff" />')
  })

  it('gives the browser’s bar the colour of the desk in the poster', () => {
    const lines = head({ look: 'poster', colours: { sand: '#ddeeff', far: '#336677' } })
    expect(lines).toContain('<meta name="theme-color" content="#336677" />')
  })

  it('refuses a look it has no colour of the browser’s bar for, by its name', () => {
    expect(() => head({ look: 'woodcut', colours: { sand: '#ddeeff' } })).toThrow('"woodcut"')
  })
})
