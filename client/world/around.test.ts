import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import type { AddressInfo } from 'node:net'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { build, createServer, type Rolldown } from 'vite'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { around } from './around'
import { buildFor, type Build } from './site'

const GAMES = [
  { world: 'salt_caravan', path: '/play/' },
  { world: 'long_weekend', path: '/long-weekend/' },
]
const ALONE = buildFor({ SETTING: 'heist' })

let root: string

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), 'around-'))
  mkdirSync(join(root, 'play'))
  writeFileSync(join(root, 'index.html'), '<!doctype html><html><head></head><body>the overview</body></html>')
  writeFileSync(join(root, 'play', 'index.html'), '<!doctype html><html><head></head><body>the game</body></html>')
})

afterEach(() => {
  rmSync(root, { recursive: true, force: true })
})

async function files(asked: Build): Promise<Map<string, string>> {
  const { output } = (await build({
    configFile: false,
    root,
    logLevel: 'silent',
    plugins: [around(asked, GAMES)],
    build: { write: false, rolldownOptions: { input: ['play/index.html'] } },
  })) as Rolldown.RolldownOutput
  return new Map(output.map((file) => [file.fileName, file.type === 'asset' ? String(file.source) : file.code]))
}

/** What a dev server for `asked` answers at each of `paths`. */
async function answers(asked: Build, ...paths: string[]): Promise<{ status: number; text: string }[]> {
  const server = await createServer({
    configFile: false,
    root,
    logLevel: 'silent',
    appType: 'mpa',
    plugins: [around(asked, GAMES)],
    server: { port: 0, host: '127.0.0.1' },
    optimizeDeps: { noDiscovery: true },
  })
  try {
    await server.listen()
    const { port } = server.httpServer!.address() as AddressInfo
    const got = await Promise.all(paths.map((path) => fetch(`http://127.0.0.1:${port}${path}`)))
    return await Promise.all(got.map(async (one) => ({ status: one.status, text: await one.text() })))
  } finally {
    await server.close()
  }
}

describe('the first page of a game alone', () => {
  it('leads to the game, in the build and on the dev server', async () => {
    const built = (await files(ALONE)).get('index.html')
    expect(built).toMatch(/http-equiv="refresh" content="0; ?url=\/play\/"/)
    expect(built).toContain('<a href="/play/">')
    const [first, game] = await answers(ALONE, '/?from=a-link', '/play/')
    expect(first).toEqual({ status: 200, text: built })
    expect(game!.text).toContain('the game')
  })

  it('is not put into a build of the site’s, whose first page is the overview', async () => {
    expect((await files(buildFor({}))).has('index.html')).toBe(false)
    expect((await files(buildFor({ SITE_GAME: JSON.stringify(GAMES[1]) }))).has('index.html')).toBe(false)
    const [first] = await answers(buildFor({}), '/')
    expect(first!.text).toContain('the overview')
  })
})

describe('another game’s address on the dev server, which shows one game at a time', () => {
  it('says how that game is started', async () => {
    const [game, other, without, unknown] = await answers(buildFor({}), '/play/', '/long-weekend/', '/long-weekend', '/nowhere/')
    expect(game!.text).toContain('the game')
    expect(other!.text).toContain('npm run dev -- rehearsal long_weekend')
    expect(without).toEqual(other)
    expect(unknown!.status).toBe(404)
  })

  it('is no page beside a game alone', async () => {
    const [other] = await answers(ALONE, '/long-weekend/')
    expect(other!.status).toBe(404)
  })
})
