import { join, resolve } from 'node:path'

import { resolveConfig } from 'vite'
import { describe, expect, it } from 'vitest'

import { world } from './plugin'

const ROOT = resolve(import.meta.dirname, '../..')

describe('the world a build is connected to', () => {
  it('is refused where there is no such folder, naming those there are', () => {
    expect(() => world('salt_caravn')).toThrow(/salt_caravn.*salt_caravan/)
  })

  it('is one of the folders by its name, never a path', () => {
    for (const path of ['../worlds/salt_caravan', '../server', '.', '']) expect(() => world(path)).toThrow(/worlds/)
  })

  it('opens its own folder and the client to the dev server, and nothing else', async () => {
    // The repository's root and server/ hold the .env and the stored runs.
    const config = await resolveConfig(
      { configFile: false, root: join(ROOT, 'client'), plugins: [world('salt_caravan')] },
      'serve',
    )
    const allowed = config.server.fs.allow.map((folder) => resolve(folder).toLowerCase())
    const open = [join(ROOT, 'client'), join(ROOT, 'worlds', 'salt_caravan')].map((folder) => folder.toLowerCase())
    expect(new Set(allowed)).toEqual(new Set(open))
  })
})
