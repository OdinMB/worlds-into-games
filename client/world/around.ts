// What answers at the addresses around a game (ADR-0065). A game alone has no overview, so its first page
// leads to it. The dev server of the site shows one game at a time, so at another game's address it says
// how to start that one.

import type { Plugin } from 'vite'

import { GAMES, type Build } from './site.ts'

function page(title: string, body: string, head = ''): string {
  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>${title}</title>${head}
  </head>
  <body>
    <p>${body}</p>
  </body>
</html>
`
}

export function around(build: Build, games = GAMES): Plugin {
  const alone = build.site === null
  const leads = `\n    <meta http-equiv="refresh" content="0; url=${build.page}" />`
  const first = page('To the game', `<a href="${build.page}">To the game</a>`, leads)

  /** The page the dev server has at `path` from here, if any. */
  function answer(path: string): string | undefined {
    if (alone) return path === '/' ? first : undefined
    const other = games.find((game) => game.world !== build.world && game.path === path.replace(/\/?$/, '/'))
    return other && page('Another game', `Start this game with <code>npm run dev -- rehearsal ${other.world}</code>.`)
  }

  return {
    name: 'around',
    configureServer(server) {
      server.middlewares.use((request, response, next) => {
        const html = answer(request.url!.split('?')[0]!)
        if (html === undefined) return next()
        response.setHeader('Content-Type', 'text/html; charset=utf-8')
        response.end(html)
      })
    },
    generateBundle() {
      if (alone) this.emitFile({ type: 'asset', fileName: 'index.html', source: first })
    },
  }
}
