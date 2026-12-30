// Connects a build to one world: the folder of worlds/ whose texts, pictures and sounds it shows
// (ADR-0060). The client's code reads that folder as `@world` and never names a world; the play page
// gets its head from it, and the files that head names (head.ts). The look the world's book names, a folder
// of src/looks/, is taken in as `@look`, and no other (ADR-0066).

import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import type { Plugin } from 'vite'

import { playHead, WORLD_FILES, type HeadBook } from './head.ts'
import type { Build } from './site.ts'

const CLIENT = dirname(dirname(fileURLToPath(import.meta.url)))
const WORLDS = join(dirname(CLIENT), 'worlds')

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

/** The looks whose shades of paper are mixed from the world's own colours where it has any (the top of
 * book.css); another brings its own. */
const MIXES_ITS_SHADES: readonly string[] = ['paper']

const foldersIn = (folder: string): string[] =>
  readdirSync(folder, { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? [entry.name] : []))

/** The styles, fonts and outlines of the look called `name`, which the client takes in as `@look`
 * (ADR-0066). */
function lookFile(name: string): string {
  const looks = join(CLIENT, 'src', 'looks')
  const names = foldersIn(looks)
  if (!names.includes(name)) throw new Error(`the world's book names no look: "${name}" is none of ${names.join(', ')}`)
  return join(looks, name, 'index.ts')
}

/** The plugin for `build`, whose world is a folder of `worlds`; an error naming those there are if none is. */
export function world(build: Build, worlds = WORLDS): Plugin {
  const names = foldersIn(worlds)
  if (!names.includes(build.world)) {
    const by = build.site === null ? 'SETTING' : 'worlds/site.json'
    throw new Error(`${by} names no world: there is no folder "${build.world}" in worlds/, which holds ${names.join(', ')}`)
  }
  const folder = join(worlds, build.world)
  const pageFile = (file: PageFile) => join(folder, 'pictures', file)
  const has = (file: PageFile) => existsSync(pageFile(file))
  const clientFile = join(folder, 'generated', 'client.json')

  /** The world's book, read each time, as it changes while the dev server runs. */
  function readBook(): HeadBook {
    const { book } = JSON.parse(readFileSync(clientFile, 'utf-8')) as { book: HeadBook }
    // A file written before there were looks names none.
    return { ...book, look: book.look ?? 'paper' }
  }

  /** The play page with the world's head in it, and marked where the book's shades of paper are to be mixed
   * from colours of the world's own. */
  function inWorld(page: string): string {
    const book = readBook()
    // A PNG says its width there.
    const png = has('icon.png') ? readFileSync(pageFile('icon.png')).readUInt32BE(16) : null
    const files = { ico: has('icon.ico'), png, touch: has('icon-touch.png'), share: has('share.jpg') }
    const head = playHead(book, files, build).join('\n    ')
    const mixes = MIXES_ITS_SHADES.includes(book.look) && Object.keys(book.colours).length > 0
    const marked = mixes ? page.replace('<html', '<html data-own-colours') : page
    // A function, since a `$` in the world's words means something in a replacement.
    return marked.replace(MARKER, () => head)
  }

  return {
    name: 'world',
    config: () => ({
      resolve: { alias: { '@world': folder, '@look': lookFile(readBook().look) } },
      // Exactly these two: the repository's root and server/ hold the .env, which no page may read.
      server: { fs: { allow: [CLIENT, folder] } },
    }),
    configureServer(server) {
      // Vite watches only its own root, and a picture added to the world must show without a restart.
      server.watcher.add(folder)
      // Which look `@look` is stands fast once the server runs.
      const { look } = readBook()
      server.watcher.on('all', (_, path) => {
        if (resolve(path) === resolve(clientFile) && existsSync(path) && readBook().look !== look) void server.restart()
      })
      server.middlewares.use((request, response, next) => {
        const file = PAGE_FILES.find((one) => request.url?.split('?')[0] === build.base + WORLD_FILES + one)
        if (file === undefined || !has(file)) return next()
        response.setHeader('Content-Type', TYPES[file])
        response.end(readFileSync(pageFile(file)))
      })
    },
    // Last, so that Vite takes none of the head's addresses for files of the client's.
    transformIndexHtml: { order: 'post', handler: (page) => (page.includes(MARKER) ? inWorld(page) : page) },
    generateBundle() {
      for (const file of PAGE_FILES.filter(has)) {
        this.emitFile({ type: 'asset', fileName: `${WORLD_FILES}${file}`, source: readFileSync(pageFile(file)) })
      }
    },
  }
}
