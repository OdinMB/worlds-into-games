// The lines a world puts into the head of its play page (play/index.html, at the page's one marker): its
// icons, its title and descriptions, what a shared link shows, and its colours.

import type { Build } from './site.ts'

/** Where the files beside a world's folders of pictures are served, under the build's own address. */
export const WORLD_FILES = 'world/'

/** The part of `book` in a world's client.json that the head is written from. */
export interface HeadBook {
  title: string
  description: string | null
  share_description: string | null
  share_alt: string | null
  /** Where the game is hosted alone, without a scheme. On the site, the site's own host counts. */
  host: string | null
  /** A folder of src/looks/. */
  look: string
  /** The look's colours, with the world's own over them. */
  colours: Readonly<Record<string, string | undefined>>
}

/** Which icons, and whether a picture for a shared link, the world has in `pictures/`. */
export interface HeadFiles {
  ico: boolean
  /** The width of `icon.png` in pixels, or null without one. */
  png: number | null
  touch: boolean
  share: boolean
}

/** The paper look's desk (`--desk` in book.css). */
const DESK = '#e4cfa9'
/** Which of the book's colours stands for the desk around it, for each look; paper mixes its own, and sand
 * comes near. */
const DESK_COLOUR: Readonly<Record<string, string | undefined>> = { paper: 'sand', poster: 'far' }

/** The colour of the browser's bar: the desk's, in `book`'s look and colours. */
function barColour({ look, colours }: HeadBook): string {
  const desk = DESK_COLOUR[look]
  if (desk === undefined) throw new Error(`no colour for the browser's bar in the look "${look}": name one in DESK_COLOUR (client/world/head.ts)`)
  return colours[desk] ?? DESK
}

function escaped(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

const named = (name: string, content: string) => `<meta name="${name}" content="${escaped(content)}" />`
const property = (name: string, content: string) => `<meta property="${name}" content="${escaped(content)}" />`

/** An open book on a round of paper, with a ribbon: the icon of a world that has none. */
function drawnIcon({ colours }: HeadBook): string {
  const umber = colours.umber ?? '#3a281e'
  const sand = colours.sand ?? '#efddbc'
  const terracotta = colours.terracotta ?? '#b4532a'
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><circle cx="16" cy="16" r="16" fill="${umber}"/>` +
    `<path d="M15 10C12 8 8 8 5 9v13c3-1 7-1 10 1zM17 10c3-2 7-2 10-1v13c-3-1-7-1-10 1z" fill="${sand}"/>` +
    `<path d="M20 8h4v9l-2-2-2 2z" fill="${terracotta}"/></svg>`
  return `<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,${encodeURIComponent(svg)}" />`
}

/** The icons' lines, their files being in `folder`. */
function icons(book: HeadBook, { ico, png, touch }: HeadFiles, folder: string): string[] {
  const lines: string[] = []
  if (ico) lines.push(`<link rel="icon" href="${folder}icon.ico" sizes="16x16 32x32 48x48" />`)
  if (png !== null) lines.push(`<link rel="icon" href="${folder}icon.png" type="image/png" sizes="${png}x${png}" />`)
  if (lines.length === 0) lines.push(drawnIcon(book))
  if (touch) lines.push(`<link rel="apple-touch-icon" href="${folder}icon-touch.png" />`)
  return lines
}

/** The picture a shared link shows, whose `folder` has to be a full address. */
function sharedPicture(folder: string, alt: string | null): string[] {
  return [
    property('og:image', `${folder}share.jpg`),
    property('og:image:width', '1200'),
    property('og:image:height', '630'),
    ...(alt === null ? [] : [property('og:image:alt', alt)]),
  ]
}

/** The book's colours in place of the palette's (index.css), or nothing where it has none of its own. */
function ownColours({ colours }: HeadBook): string[] {
  const set = Object.entries(colours).map(([name, value]) => `--color-${name}:${value}`)
  return set.length === 0 ? [] : [`<style>:root{${set.join(';')}}</style>`]
}

/** The head's lines for `book` in `build`, in the order they stand on the page. A game of the site has the
 * site's name and host; one alone its own title and, where its world gives one, its own host. */
export function playHead(book: HeadBook, files: HeadFiles, { site, page, base }: Build): string[] {
  const host = site?.host ?? book.host
  const origin = host === null ? null : `https://${host}`
  const folder = `${base}${WORLD_FILES}`
  const shared = book.share_description ?? book.description
  const picture = origin !== null && files.share ? sharedPicture(`${origin}${folder}`, book.share_alt) : []
  return [
    ...icons(book, files, folder),
    `<title>${escaped(book.title)}</title>`,
    ...(book.description === null ? [] : [named('description', book.description)]),
    ...(origin === null ? [] : [`<link rel="canonical" href="${origin}${page}" />`]),
    named('theme-color', barColour(book)),
    property('og:type', 'website'),
    property('og:site_name', site?.name ?? book.title),
    ...(origin === null ? [] : [property('og:url', `${origin}${page}`)]),
    property('og:title', book.title),
    ...(shared === null ? [] : [property('og:description', shared)]),
    ...picture,
    named('twitter:card', picture.length === 0 ? 'summary' : 'summary_large_image'),
    ...ownColours(book),
  ]
}
