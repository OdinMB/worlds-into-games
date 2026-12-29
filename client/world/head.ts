// The lines a world puts into the head of its play page (play/index.html, at the page's one marker): its
// icons, its title and descriptions, what a shared link shows, and its colours.

/** Where the play page is, and where the files beside a world's folders of pictures are served. */
const PLAY = '/play/'
export const WORLD_FILES = '/world/'

/** The part of `book` in a world's client.json that the head is written from. */
export interface HeadBook {
  title: string
  description: string | null
  share_description: string | null
  share_alt: string | null
  /** Where the game is hosted, without a scheme. */
  host: string | null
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

interface Options {
  files: HeadFiles
  /** The name of the site around the game, or null where the game is a site by itself. */
  siteName: string | null
}

/** The desk's paper (`--desk` in book.css), which a world's own sand stands in for. */
const DESK = '#e4cfa9'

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

function icons(book: HeadBook, { ico, png, touch }: HeadFiles): string[] {
  const lines: string[] = []
  if (ico) lines.push(`<link rel="icon" href="${WORLD_FILES}icon.ico" sizes="16x16 32x32 48x48" />`)
  if (png !== null) lines.push(`<link rel="icon" href="${WORLD_FILES}icon.png" type="image/png" sizes="${png}x${png}" />`)
  if (lines.length === 0) lines.push(drawnIcon(book))
  if (touch) lines.push(`<link rel="apple-touch-icon" href="${WORLD_FILES}icon-touch.png" />`)
  return lines
}

/** The picture a shared link shows, which has to be named by its full address. */
function sharedPicture(site: string, alt: string | null): string[] {
  return [
    property('og:image', `${site}${WORLD_FILES}share.jpg`),
    property('og:image:width', '1200'),
    property('og:image:height', '630'),
    ...(alt === null ? [] : [property('og:image:alt', alt)]),
  ]
}

/** The world's own colours in place of the palette's (index.css), or nothing where it sets none. */
function ownColours({ colours }: HeadBook): string[] {
  const set = Object.entries(colours).map(([name, value]) => `--color-${name}:${value}`)
  return set.length === 0 ? [] : [`<style>:root{${set.join(';')}}</style>`]
}

/** The head's lines for `book`, in the order they stand on the page. */
export function playHead(book: HeadBook, { files, siteName }: Options): string[] {
  const site = book.host === null ? null : `https://${book.host}`
  const shared = book.share_description ?? book.description
  const picture = site !== null && files.share ? sharedPicture(site, book.share_alt) : []
  return [
    ...icons(book, files),
    `<title>${escaped(book.title)}</title>`,
    ...(book.description === null ? [] : [named('description', book.description)]),
    ...(site === null ? [] : [`<link rel="canonical" href="${site}${PLAY}" />`]),
    named('theme-color', book.colours.sand ?? DESK),
    property('og:type', 'website'),
    property('og:site_name', siteName ?? book.title),
    ...(site === null ? [] : [property('og:url', `${site}${PLAY}`)]),
    property('og:title', book.title),
    ...(shared === null ? [] : [property('og:description', shared)]),
    ...picture,
    named('twitter:card', picture.length === 0 ? 'summary' : 'summary_large_image'),
    ...ownColours(book),
  ]
}
