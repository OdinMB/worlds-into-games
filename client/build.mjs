// `npm run build`: what dist/ holds (ADR-0065). With SETTING, that world's game alone; without, the owner's
// site, one Vite build per game of worlds/site.json, each further one in the folder of its address. Every
// build is a process of its own, since Vite reads its config, and so its world, once.

import { spawnSync } from 'node:child_process'
import { readFileSync, realpathSync, renameSync, rmdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const CLIENT = dirname(fileURLToPath(import.meta.url))
const VITE = join(CLIENT, 'node_modules', 'vite', 'bin', 'vite.js')

/** Builds into `folder`, which is emptied first: the further game `game` of the site, or without one what
 * the environment asks for (world/site.ts). `say` is Vite's log level. */
function build(folder, say, game) {
  // Named here, since a test runner's own NODE_ENV would make a development build.
  const env = { ...process.env, NODE_ENV: 'production', SITE_GAME: game === undefined ? '' : JSON.stringify(game) }
  const args = [VITE, 'build', '--outDir', folder, '--emptyOutDir', '--logLevel', say]
  const { status } = spawnSync(process.execPath, args, { cwd: CLIENT, env, stdio: 'inherit' })
  const what = game?.world ?? (process.env.SETTING || "the site's first game")
  if (status !== 0) throw new Error(`The client's build failed for ${what}; see above.`)
}

/** Builds the site into `outDir`: its first game, always the first of site.json, beside the overview and the
 * legal pages, then each of `games` after the first. Where the environment has a `SETTING`, `buildFor` in
 * world/site.ts makes the first build that world's game alone, and nothing follows. Its types are in
 * build.d.mts. */
export function buildAll(games, outDir, say = 'info') {
  build(outDir, say)
  if (process.env.SETTING) return
  for (const game of games.slice(1)) {
    const folder = join(outDir, game.path)
    build(folder, say, game)
    // Vite writes a page where it stands in client/, and this game is played at its folder's own address.
    renameSync(join(folder, 'play', 'index.html'), join(folder, 'index.html'))
    rmdirSync(join(folder, 'play'))
  }
}

// Links are followed, as Node does for a module's own address: otherwise nothing would be built, silently.
if (realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const games = JSON.parse(readFileSync(join(CLIENT, '..', 'worlds', 'site.json'), 'utf-8'))
  buildAll(games, join(CLIENT, 'dist'))
}
