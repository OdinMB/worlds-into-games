import { afterEach, describe, expect, it, vi } from 'vitest'

const KEY = 'salt-caravan.pace'

afterEach(() => {
  vi.unstubAllGlobals()
})

/** A fresh copy of the module, so its first read of storage happens within the test. */
async function freshPace() {
  vi.resetModules()
  return import('./pace')
}

/** A storage holding `entries`, as a browser's does. */
function memoryStorage(entries: Record<string, string> = {}): Storage {
  const map = new Map(Object.entries(entries))
  return {
    get length() {
      return map.size
    },
    clear: () => map.clear(),
    getItem: (key) => map.get(key) ?? null,
    key: (index) => [...map.keys()].at(index) ?? null,
    removeItem: (key) => {
      map.delete(key)
    },
    setItem: (key, value) => {
      map.set(key, value)
    },
  }
}

function refused(): never {
  throw new DOMException('The operation is insecure.', 'SecurityError')
}

/** This browser's storage, unreachable: reaching for it throws, as a sandboxed page's does. */
function unreachableStorage(): void {
  vi.stubGlobal('localStorage', memoryStorage())
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, get: refused })
}

describe('the pace', () => {
  it('reads one beat at a time where nothing is stored, where something unknown is, or where there is no storage', async () => {
    vi.stubGlobal('localStorage', memoryStorage())
    expect((await freshPace()).getPace()).toBe('one')
    vi.stubGlobal('localStorage', memoryStorage({ [KEY]: 'fast' }))
    expect((await freshPace()).getPace()).toBe('one')
    vi.stubGlobal('localStorage', undefined)
    expect((await freshPace()).getPace()).toBe('one')
  })

  it('reads a stored all at once, on first asking rather than on loading', async () => {
    vi.stubGlobal('localStorage', memoryStorage())
    const pace = await freshPace()
    vi.stubGlobal('localStorage', memoryStorage({ [KEY]: 'all' }))
    expect(pace.getPace()).toBe('all')
  })

  it('keeps a pace set for the next visit, and tells each listener until it stops listening', async () => {
    const storage = memoryStorage()
    vi.stubGlobal('localStorage', storage)
    const pace = await freshPace()
    const listener = vi.fn()
    const stop = pace.subscribePace(listener)
    pace.setPace('all')
    expect(pace.getPace()).toBe('all')
    expect(listener).toHaveBeenCalledTimes(1)
    stop()
    pace.setPace('one')
    expect(listener).toHaveBeenCalledTimes(1)
    pace.setPace('all')
    expect((await freshPace()).getPace()).toBe('all')
  })

  it('holds the pace in memory, raising nothing, where storage throws on read', async () => {
    vi.stubGlobal('localStorage', { ...memoryStorage({ [KEY]: 'all' }), getItem: refused })
    const pace = await freshPace()
    expect(pace.getPace()).toBe('one')
    pace.setPace('all')
    expect(pace.getPace()).toBe('all')

    unreachableStorage()
    const unreachable = await freshPace()
    expect(unreachable.getPace()).toBe('one')
    unreachable.setPace('all')
    expect(unreachable.getPace()).toBe('all')
  })

  it('holds a pace set in memory, raising nothing and still telling its listeners, where storage throws on write', async () => {
    vi.stubGlobal('localStorage', { ...memoryStorage(), setItem: refused })
    const pace = await freshPace()
    const listener = vi.fn()
    pace.subscribePace(listener)
    pace.setPace('all')
    expect(pace.getPace()).toBe('all')
    expect(listener).toHaveBeenCalledTimes(1)
  })
})
