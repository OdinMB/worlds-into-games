// Connects a build to one world: the folder of worlds/ whose texts, pictures and sounds it shows
// (ADR-0060). The client's code reads that folder as `@world` and never names a world.

import { readdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import type { Plugin } from 'vite'

const CLIENT = dirname(dirname(fileURLToPath(import.meta.url)))
const WORLDS = join(dirname(CLIENT), 'worlds')

/** The plugin for the world in the folder `name`; an error naming those there are if none is. */
export function world(name: string): Plugin {
  const names = readdirSync(WORLDS, { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? [entry.name] : []))
  if (!names.includes(name)) {
    throw new Error(`SETTING names no world: there is no folder "${name}" in worlds/, which holds ${names.join(', ')}`)
  }
  const folder = join(WORLDS, name)
  return {
    name: 'world',
    config: () => ({
      resolve: { alias: { '@world': folder } },
      // Exactly these two: the repository's root and server/ hold the .env, which no page may read.
      server: { fs: { allow: [CLIENT, folder] } },
    }),
    // Vite watches only its own root, and a picture added to the world must show without a restart.
    configureServer(server) {
      server.watcher.add(folder)
    },
  }
}
