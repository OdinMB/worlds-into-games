import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

import { around } from './world/around.ts'
import { world } from './world/plugin.ts'
import { buildFor } from './world/site.ts'

// One game, with the site around it or alone; build.mjs runs one build for each game of the site.
const build = buildFor(process.env)

export default defineConfig({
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
})
