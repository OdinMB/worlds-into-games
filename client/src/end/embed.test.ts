// @vitest-environment jsdom
// `pictureData` needs a canvas, which jsdom has none of; it is looked at in a browser.
import { afterEach, describe, expect, it, vi } from 'vitest'

import { fileData } from './embed'

afterEach(() => {
  vi.unstubAllGlobals()
})

/** Has the host answer with a font's four bytes and this status. */
function answering(status: number): void {
  // jsdom's own Blob, the only one its FileReader reads.
  const blob = async () => new Blob(['wOF2'], { type: 'font/woff2' })
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: status === 200, status, blob })))
}

describe('a file of the game as a data address', () => {
  it('holds the file’s kind and its bytes', async () => {
    answering(200)
    expect(await fileData('/assets/face.woff2')).toBe('data:font/woff2;base64,d09GMg==')
  })

  it('is refused where the host answers with an error, whatever came with it', async () => {
    answering(404)
    await expect(fileData('/assets/face.woff2')).rejects.toThrow('404')
  })
})
