// Stand-ins for the browser's storage in the client's unit tests: one that keeps what is written,
// and the ways a browser refuses its own.

import { vi } from 'vitest'

/** A storage holding `entries`, as a browser's does. */
export function memoryStorage(entries: Record<string, string> = {}): Storage {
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

export function refused(): never {
  throw new DOMException('The operation is insecure.', 'SecurityError')
}

/** This browser's storage, unreachable: reaching for it throws, as a sandboxed page's does. */
export function unreachableStorage(): void {
  vi.stubGlobal('localStorage', memoryStorage())
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, get: refused })
}
