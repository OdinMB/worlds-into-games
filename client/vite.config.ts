import { defineConfig, type UserConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

import { around } from './world/around.ts'
import { world } from './world/plugin.ts'
import { buildFor, type Build } from './world/site.ts'

/** What Vite needs for `build`: one game, with the site around it or alone. The tests of each world run
 * on theirs (vitest.config.ts). */
export function configFor(build: Build): UserConfig {
  return {
    base: build.base,
    plugins: [react(), tailwindcss(), world(build), around(build)],
    // Each page is an HTML file of its own (ADR-0056): an address without one is a 404.
    appType: 'mpa',
    // The pictures and icons of the overview and the legal pages.
    publicDir: build.withPages ? 'public' : false,
    // The first is `%PUBLIC_HOST%` in those pages; the others are declared in src/env.d.ts. All are texts, since
    // vitest hands them on as such: `false` would come to a test as 'false', which counts as true.
    define: {
      'import.meta.env.PUBLIC_HOST': JSON.stringify(build.site?.host ?? ''),
      'import.meta.env.WITH_SITE': JSON.stringify(build.site === null ? '' : 'yes'),
      'import.meta.env.WORLD': JSON.stringify(build.world),
    },
    build: {
      rolldownOptions: {
        input: build.withPages
          ? ['index.html', 'play/index.html', 'imprint/index.html', 'privacy/index.html']
          : ['play/index.html'],
      },
    },
    server: {
      proxy: {
        '/api': 'http://localhost:8000',
      },
    },
  }
}

// The game the environment asks for; build.mjs runs one build for each game of the site. A function, so that
// whoever only wants `configFor` does not ask the environment.
export default defineConfig(() => configFor(buildFor(process.env)))
