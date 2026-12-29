import { describe, expect, it } from 'vitest'

import { inFolder } from './folder'

describe('the files of a world’s folder', () => {
  it('are named by their path inside it, whatever stands before', () => {
    const found = { '../../../worlds/x/pictures/crew/a.webp': '/1', '/pictures/worlds/x/pictures/book/camp.png': '/2' }
    expect(inFolder(found, 'pictures')).toEqual(
      new Map([
        ['crew/a.webp', '/1'],
        ['book/camp.png', '/2'],
      ]),
    )
  })
})
