// The types of build.mjs, which Node runs as it is, for the test that builds with it (world/build.test.ts).

import type { Game } from './world/site.ts'

export function buildAll(games: readonly Game[], outDir: string, say?: 'info' | 'warn' | 'error' | 'silent'): void
