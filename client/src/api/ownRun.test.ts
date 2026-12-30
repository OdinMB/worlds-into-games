import { afterEach, describe, expect, it, vi } from 'vitest'

import { memoryStorage, refused, unreachableStorage } from '../testing/storage'
import { forgetRun, keepRun, ownRun, runKey } from './ownRun'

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

  it('is kept under the name it has always had for Salt Caravan', () => {
    // Or everyone on the road would lose their run.
    expect(runKey('salt_caravan')).toBe('salt-caravan.run')
    const storage = memoryStorage()
    vi.stubGlobal('localStorage', storage)
    keepRun(ID, 'salt_caravan')
    expect(storage.getItem('salt-caravan.run')).toBe(ID)
  })

  it('is each game’s own: keeping or forgetting one leaves the other', () => {
    vi.stubGlobal('localStorage', memoryStorage())
    const other = 'f'.repeat(32)
    keepRun(ID, 'salt_caravan')
    keepRun(other, 'long_weekend')
    expect([ownRun('salt_caravan'), ownRun('long_weekend')]).toEqual([ID, other])
    forgetRun(ID, 'long_weekend')
    forgetRun(other, 'long_weekend')
    expect([ownRun('salt_caravan'), ownRun('long_weekend')]).toEqual([ID, null])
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
