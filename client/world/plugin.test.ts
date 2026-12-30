import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import type { AddressInfo } from 'node:net'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

import { build, createServer, resolveConfig, type InlineConfig, type Rolldown } from 'vite'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { world } from './plugin'
import { buildFor, type Build } from './site'

const alone = (name: string) => buildFor({ SETTING: name })
const ROOT = resolve(import.meta.dirname, '../..')
const PLAY_PAGE = readFileSync(join(ROOT, 'client', 'play', 'index.html'), 'utf-8')

describe('the world a build is connected to', () => {
  it('is refused where there is no such folder, naming those there are', () => {
    expect(() => world(alone('salt_caravn'))).toThrow(/salt_caravn.*salt_caravan/)
  })

  it('is one of the folders by its name, never a path', () => {
    for (const path of ['../worlds/salt_caravan', '../server', '.']) expect(() => world(alone(path))).toThrow(/worlds/)
  })

  it('opens its own folder and the client to the dev server, and nothing else', async () => {
    // The repository's root and server/ hold the .env and the stored runs.
    const config = await resolveConfig(
      { configFile: false, root: join(ROOT, 'client'), plugins: [world(alone('salt_caravan'))] },
      'serve',
    )
    const allowed = config.server.fs.allow.map((folder) => resolve(folder).toLowerCase())
    const open = [join(ROOT, 'client'), join(ROOT, 'worlds', 'salt_caravan')].map((folder) => folder.toLowerCase())
    expect(new Set(allowed)).toEqual(new Set(open))
  })
})

describe('the play page', () => {
  let folder: string

  beforeEach(() => {
    folder = mkdtempSync(join(tmpdir(), 'world-'))
    mkdirSync(join(folder, 'client', 'play'), { recursive: true })
    // The game's own page, without the game.
    writeFileSync(join(folder, 'client', 'play', 'index.html'), PLAY_PAGE.replace(/<script.*<\/script>/, ''))
  })

  afterEach(() => {
    rmSync(folder, { recursive: true, force: true })
  })

  const clientFile = () => join(folder, 'worlds', 'heist', 'generated', 'client.json')

  /** Writes the heist's client.json; without a look, as an older file is. */
  function writeBook(colours: Record<string, string>, look?: string): void {
    const book = { title: 'The Heist', description: null, share_description: null, share_alt: null, host: null, look, colours }
    writeFileSync(clientFile(), JSON.stringify({ book }))
  }

  /** A world called `heist` with these colours and files in its `pictures/`, built as asked. */
  function heist(colours: Record<string, string>, pictures: Record<string, Buffer> = {}, asked: Build = alone('heist'), look?: string): InlineConfig {
    const worlds = join(folder, 'worlds')
    for (const part of ['generated', 'pictures']) mkdirSync(join(worlds, 'heist', part), { recursive: true })
    writeBook(colours, look)
    for (const [name, data] of Object.entries(pictures)) writeFileSync(join(worlds, 'heist', 'pictures', name), data)
    return { configFile: false, root: join(folder, 'client'), base: asked.base, logLevel: 'silent', plugins: [world(asked, worlds)] }
  }

  async function built(config: InlineConfig): Promise<Map<string, string>> {
    const rolldownOptions = { input: ['play/index.html'] }
    const { output } = (await build({ ...config, build: { write: false, rolldownOptions } })) as Rolldown.RolldownOutput
    return new Map(output.map((file) => [file.fileName, file.type === 'asset' ? String(file.source) : file.code]))
  }

  /** The start of a PNG `width` pixels wide, as far as anyone reads it here. */
  function png(width: number): Buffer {
    const data = Buffer.alloc(24)
    data.write('PNG', 1)
    data.write('IHDR', 12)
    data.writeUInt32BE(width, 16)
    return data
  }

  it('is given the world’s head by the build, and the files that names', async () => {
    const files = await built(heist({}, { 'icon.png': png(512), 'share.jpg': Buffer.from('a picture') }))
    const page = files.get('play/index.html')!
    expect(page).toContain('<title>The Heist</title>')
    expect(page).toContain('href="/world/icon.png" type="image/png" sizes="512x512"')
    expect(page).not.toContain('icon.ico')
    expect([...files.keys()].filter((name) => name.startsWith('world/')).sort()).toEqual(['world/icon.png', 'world/share.jpg'])
    expect(files.get('world/share.jpg')).toBe('a picture')
  })

  it('names the files under its own folder for a further game of the site, whose output is that folder', async () => {
    const further = buildFor({ SITE_GAME: '{ "world": "heist", "path": "/the-heist/" }' })
    const files = await built(heist({}, { 'icon.png': png(512) }, further))
    expect(files.get('play/index.html')).toContain('href="/the-heist/world/icon.png"')
    expect(files.has('world/icon.png')).toBe(true)
  })

  it('is marked where the world has colours of its own, and only there', async () => {
    const marked = /<html[^>]* data-own-colours/
    expect((await built(heist({ sand: '#ddeeff' }))).get('play/index.html')).toMatch(marked)
    expect((await built(heist({}))).get('play/index.html')).not.toMatch(marked)
    // The poster says which of its colours each paper has; nothing is mixed for it.
    expect((await built(heist({ sand: '#ddeeff' }, {}, alone('heist'), 'poster'))).get('play/index.html')).not.toMatch(marked)
  })

  it.each([
    ['the look its book names', 'poster', 'poster'],
    ['paper where the file names none', undefined, 'paper'],
  ])('is drawn in %s', async (_, named, look) => {
    const config = await resolveConfig(heist({}, {}, alone('heist'), named), 'build')
    const { replacement } = config.resolve.alias.find(({ find }) => find === '@look')!
    expect(resolve(replacement)).toBe(join(ROOT, 'client', 'src', 'looks', look, 'index.ts'))
  })

  it('is refused in a look there is not, naming those there are', async () => {
    await expect(resolveConfig(heist({}, {}, alone('heist'), 'postr'), 'build')).rejects.toThrow(/postr.*paper, poster/)
  })

  it('starts the dev server again where the world takes another look, and for no other change', async () => {
    const server = await createServer({ ...heist({}, {}, alone('heist'), 'poster'), server: { middlewareMode: true, ws: false, watch: null } })
    const restart = vi.spyOn(server, 'restart').mockResolvedValue()
    const rewritten = () => server.watcher.emit('all', 'change', clientFile())
    try {
      writeBook({ sand: '#ddeeff' }, 'poster')
      rewritten()
      expect(restart).not.toHaveBeenCalled()
      writeBook({}, 'paper')
      server.watcher.emit('all', 'change', join(folder, 'worlds', 'heist', 'crew.yaml'))
      expect(restart).not.toHaveBeenCalled()
      rewritten()
      expect(restart).toHaveBeenCalledOnce()
    } finally {
      await server.close()
    }
  })

  it('has the same from the dev server, where no other file of the world is served that way', async () => {
    const config = heist({ sand: '#ddeeff' }, { 'share.jpg': Buffer.from('a picture') })
    // The page lies outside the real client here, which the plugin opens.
    const fs = { allow: [join(folder, 'client')] }
    const server = await createServer({ ...config, appType: 'mpa', server: { port: 0, host: '127.0.0.1', fs }, optimizeDeps: { noDiscovery: true } })
    try {
      await server.listen()
      const { port } = server.httpServer!.address() as AddressInfo
      const get = (path: string) => fetch(`http://127.0.0.1:${port}${path}`)
      const page = await (await get('/play/')).text()
      expect(page).toContain('<title>The Heist</title>')
      expect(page).toContain('data-own-colours')
      const picture = await get('/world/share.jpg')
      expect([picture.status, await picture.text()]).toEqual([200, 'a picture'])
      expect((await get('/world/icon.png')).status).toBe(404)
      expect((await get('/world/generated/client.json')).status).toBe(404)
    } finally {
      await server.close()
    }
  })
})
