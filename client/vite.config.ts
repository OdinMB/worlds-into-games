import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

import { world } from './world/plugin.ts'

/** The site's public host, which the credit in the pages' footers names (`%PUBLIC_HOST%` there): a
 * domain of its own, once it has one, changes it here and as `host` in Salt Caravan's book.yaml. */
const PUBLIC_HOST = 'worlds-into-games.onrender.com'

export default defineConfig({
  // The world the game is played in, by its folder's name, as for the server.
  plugins: [react(), tailwindcss(), world(process.env.SETTING || 'salt_caravan')],
  // Four pages, each an HTML file of its own (ADR-0056): an address without one is a 404.
  appType: 'mpa',
  define: { 'import.meta.env.PUBLIC_HOST': JSON.stringify(PUBLIC_HOST) },
  build: {
    rolldownOptions: {
      input: ['index.html', 'play/index.html', 'imprint/index.html', 'privacy/index.html'],
    },
  },
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
