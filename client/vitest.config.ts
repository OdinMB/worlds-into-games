// Two sets of tests: all of them run on the owner's site with its first game, and `*.otherworld.test.*`
// on another world's game alone. Which world the shell's `SETTING` names plays no part.

import { configDefaults, defineConfig, type TestProjectInlineConfiguration } from 'vitest/config'

import { configFor } from './vite.config.ts'
import { buildFor } from './world/site.ts'

const OTHER_WORLD = '**/*.otherworld.test.{ts,tsx}'

function project(name: string, setting: string | undefined, files: { include?: string[]; exclude?: string[] }): TestProjectInlineConfiguration {
  const config = configFor(buildFor({ SETTING: setting }))
  // Vitest writes what `define` says of `import.meta.env` where both projects read it, so each is told its own.
  const env = Object.fromEntries(
    Object.entries(config.define!).map(([key, value]) => [key.replace('import.meta.env.', ''), JSON.parse(String(value)) as string]),
  )
  // Vitest empties every stylesheet, one that a test reads as text too, unless told otherwise.
  return { ...config, test: { name, env, css: { include: [/\?raw$/] }, ...files } }
}

export default defineConfig({
  test: {
    projects: [
      project('site', undefined, { exclude: [...configDefaults.exclude, OTHER_WORLD] }),
      project('other world', 'long_weekend', { include: [OTHER_WORLD] }),
    ],
  },
})
