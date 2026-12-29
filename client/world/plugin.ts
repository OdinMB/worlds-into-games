// Connects a build to one world: the folder of worlds/ whose texts, pictures and sounds it shows
// (ADR-0060). The client's code reads that folder as `@world` and never names a world; the play page
// gets its head from it, and the files that head names (head.ts).

import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import type { Plugin } from 'vite'

import { playHead, WORLD_FILES, type HeadBook } from './head.ts'

const CLIENT = dirname(dirname(fileURLToPath(import.meta.url)))
const WORLDS = join(dirname(CLIENT), 'worlds')

/** The site every build has around the game: the overview and the legal pages. */
const SITE_NAME = 'Worlds into Games'

/** Where the play page takes the world's head. */
const MARKER = "<!-- the world's head -->"

/** The files of `pictures/` that belong to the page itself, not to the book on it, and what each is. */
const TYPES = {
  'icon.ico': 'image/x-icon',
  'icon.png': 'image/png',
  'icon-touch.png': 'image/png',
  'share.jpg': 'image/jpeg',
} as const
type PageFile = keyof typeof TYPES
const PAGE_FILES = Object.keys(TYPES) as PageFile[]

/** The plugin for the world in the folder `name` of `worlds`; an error naming those there are if none is. */
export function world(name: string, worlds = WORLDS): Plugin {
  const names = readdirSync(worlds, { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? [entry.name] : []))
  if (!names.includes(name)) {
    throw new Error(`SETTING names no world: there is no folder "${name}" in worlds/, which holds ${names.join(', ')}`)
  }
  const folder = join(worlds, name)
  const pageFile = (file: PageFile) => join(folder, 'pictures', file)
  const has = (file: PageFile) => existsSync(pageFile(file))

  /** The play page with the world's head in it, and marked where the world has colours of its own, which
   * the book's shades of paper are then mixed from (book.css). */
  function inWorld(page: string): string {
    // Read each time, as it changes while the dev server runs.
    const { book } = JSON.parse(readFileSync(join(folder, 'generated', 'client.json'), 'utf-8')) as { book: HeadBook }
    // A PNG says its width there.
    const png = has('icon.png') ? readFileSync(pageFile('icon.png')).readUInt32BE(16) : null
    const files = { ico: has('icon.ico'), png, touch: has('icon-touch.png'), share: has('share.jpg') }
    const head = playHead(book, { files, siteName: SITE_NAME }).join('\n    ')
    const marked = Object.keys(book.colours).length === 0 ? page : page.replace('<html', '<html data-own-colours')
    // A function, since a `$` in the world's words means something in a replacement.
    return marked.replace(MARKER, () => head)
  }

  return {
    name: 'world',
    config: () => ({
      resolve: { alias: { '@world': folder } },
      // Exactly these two: the repository's root and server/ hold the .env, which no page may read.
      server: { fs: { allow: [CLIENT, folder] } },
    }),
    configureServer(server) {
      // Vite watches only its own root, and a picture added to the world must show without a restart.
      server.watcher.add(folder)
      server.middlewares.use((request, response, next) => {
        const file = PAGE_FILES.find((one) => request.url?.split('?')[0] === WORLD_FILES + one)
        if (file === undefined || !has(file)) return next()
        response.setHeader('Content-Type', TYPES[file])
        response.end(readFileSync(pageFile(file)))
      })
    },
    // Last, so that Vite takes none of the head's addresses for files of the client's.
    transformIndexHtml: { order: 'post', handler: (page) => (page.includes(MARKER) ? inWorld(page) : page) },
    generateBundle() {
      for (const file of PAGE_FILES.filter(has)) {
        this.emitFile({ type: 'asset', fileName: `${WORLD_FILES.slice(1)}${file}`, source: readFileSync(pageFile(file)) })
      }
    },
  }
}
