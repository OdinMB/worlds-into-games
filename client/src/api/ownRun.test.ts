import { afterEach, describe, expect, it, vi } from 'vitest'

import { memoryStorage, refused, unreachableStorage } from '../testing/storage'
import { forgetRun, keepRun, ownRun } from './ownRun'

const ID = '0123456789abcdef0123456789abcdef'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('this browser’s run', () => {
  it('is the one kept last, until it is forgotten', () => {
    vi.stubGlobal('localStorage', memoryStorage())
    expect(ownRun()).toBeNull()
    keepRun(ID)
    expect(ownRun()).toBe(ID)
    keepRun('f'.repeat(32))
    expect(ownRun()).toBe('f'.repeat(32))
    forgetRun('f'.repeat(32))
    expect(ownRun()).toBeNull()
  })

  it('is not forgotten with another run, which a second tab still showed', () => {
    vi.stubGlobal('localStorage', memoryStorage())
    keepRun(ID)
    forgetRun('f'.repeat(32))
    expect(ownRun()).toBe(ID)
  })

  it.each(['', 'r', ID.toUpperCase(), `${ID}0`, `../${ID}`, `${ID}\n`])(
    'is none where what is stored is no run id: %j',
    (stored) => {
      vi.stubGlobal('localStorage', memoryStorage({ 'salt-caravan.run': stored }))
      expect(ownRun()).toBeNull()
    },
  )

  it('is none, raising nothing, where storage throws', () => {
    vi.stubGlobal('localStorage', { ...memoryStorage(), getItem: refused, setItem: refused, removeItem: refused })
    keepRun(ID)
    expect(ownRun()).toBeNull()
    forgetRun(ID)

    unreachableStorage()
    keepRun(ID)
    expect(ownRun()).toBeNull()
    forgetRun(ID)
  })
})
