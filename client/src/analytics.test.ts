import { describe, expect, it } from 'vitest'

import { counts } from './analytics'

describe('counting a visit', () => {
  it.each(['narrative-rogue.onrender.com', 'salt.example'])('counts on the real site, %s', (host) => {
    expect(counts(true, host)).toBe(true)
  })

  it.each(['localhost', 'game.localhost', '127.0.0.1', '192.168.0.12', '[::1]', 'my-laptop'])(
    'never counts a build looked at locally, on %s',
    (host) => {
      expect(counts(true, host)).toBe(false)
    },
  )

  it('never counts in development', () => {
    expect(counts(false, 'narrative-rogue.onrender.com')).toBe(false)
  })
})
