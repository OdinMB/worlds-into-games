import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { book } from '../world/world'

afterEach(() => vi.unstubAllEnvs())

/** Where the links lead in a build with this `WITH_SITE`. */
async function addresses(withSite: 'yes' | ''): Promise<string[]> {
  vi.stubEnv('WITH_SITE', withSite)
  vi.resetModules()
  const { SiteLinks } = await import('./SiteLinks')
  return [...renderToStaticMarkup(<SiteLinks />).matchAll(/href="([^"]*)"/g)].map((link) => link[1]!)
}

describe('the links out of the game', () => {
  it('lead to the overview and the legal pages on the site', async () => {
    expect(await addresses('yes')).toEqual(['/', '/imprint/', '/privacy/'])
  })

  it('lead only to the source code where the game is alone', async () => {
    expect(await addresses('')).toEqual([book.source_url])
  })
})
