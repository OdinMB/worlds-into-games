import { afterEach, describe, expect, it, vi } from 'vitest'

import { memoryStorage, refused, unreachableStorage } from '../testing/storage'

const KEY = 'salt-caravan.sound'
const DEFAULT = { on: true, music: 6, effects: 8 }

afterEach(() => {
  vi.unstubAllGlobals()
})

/** A fresh copy of the module over a browser that has `stored`, so it reads storage in the test. */
async function freshSound(stored?: string) {
  vi.stubGlobal('localStorage', memoryStorage(stored === undefined ? {} : { [KEY]: stored }))
  vi.resetModules()
  return import('./sound')
}

describe('the sound settings', () => {
  it('are the defaults where nothing is stored, and store nothing by being read', async () => {
    expect((await freshSound()).getSound()).toEqual(DEFAULT)
    expect(localStorage.getItem(KEY)).toBeNull()
  })

  it('are what was stored', async () => {
    const kept = { on: false, music: 0, effects: 10 }
    expect((await freshSound(JSON.stringify(kept))).getSound()).toEqual(kept)
  })

  it.each(['{', '7', 'null', '[]', '"loud"'])('read as the defaults from %s', async (broken) => {
    expect((await freshSound(broken)).getSound()).toEqual(DEFAULT)
  })

  it('read only what is no volume, or no switch, as the default', async () => {
    const broken = JSON.stringify({ on: 'yes', music: 11, effects: 3 })
    expect((await freshSound(broken)).getSound()).toEqual({ on: true, music: 6, effects: 3 })
    const more = JSON.stringify({ on: false, music: -1, effects: 2.5 })
    expect((await freshSound(more)).getSound()).toEqual({ on: false, music: 6, effects: 8 })
  })

  it('keep a change for the next visit beside what did not change, and tell each listener', async () => {
    const sound = await freshSound()
    const listener = vi.fn()
    const stop = sound.subscribeSound(listener)
    sound.setSound({ music: 2 })
    expect(sound.getSound()).toEqual({ ...DEFAULT, music: 2 })
    expect(listener).toHaveBeenCalledTimes(1)
    stop()
    sound.setSound({ on: false })
    expect(listener).toHaveBeenCalledTimes(1)
    expect((await freshSound(localStorage.getItem(KEY)!)).getSound()).toEqual({ on: false, music: 2, effects: 8 })
  })

  it('hold in memory, raising nothing, where storage throws', async () => {
    vi.resetModules()
    vi.stubGlobal('localStorage', { ...memoryStorage(), setItem: refused })
    const unwritable = await import('./sound')
    unwritable.setSound({ on: false })
    expect(unwritable.getSound().on).toBe(false)

    vi.resetModules()
    unreachableStorage()
    const unreachable = await import('./sound')
    expect(unreachable.getSound()).toEqual(DEFAULT)
    unreachable.setSound({ effects: 1 })
    expect(unreachable.getSound().effects).toBe(1)
  })
})
