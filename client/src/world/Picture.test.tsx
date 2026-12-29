// @vitest-environment jsdom
import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { CardGifts } from '../crew/CardGifts'
import { Picture } from './Picture'
import type { PictureRef } from './pictures'
import { StandIn } from './standIns'
import { catalogue } from './world'

afterEach(cleanup)

const NONE = 'nobody-drew-it'
const PIECES = ['crew', 'item', 'gift', 'rite', 'custom', 'challenge', 'place'] as const
const BOOK = ['camp', 'company', 'arch', 'token', 'set-out', 'here-mark', 'rest-mark', 'end-mark'] as const
const everything: PictureRef[] = [
  ...PIECES.map((kind) => ({ kind, id: NONE })),
  ...BOOK.map((id) => ({ kind: 'book', id }) as const),
]

describe('a picture', () => {
  it('is the world’s file where there is one', () => {
    const { container, getByAltText } = render(
      <Picture of={{ kind: 'crew', id: 'halima' }} alt="Halima" className="cut" />,
    )
    expect(getByAltText('Halima').getAttribute('src')).toMatch(/crew\/halima\.webp/)
    expect(getByAltText('Halima').className).toBe('cut')
    expect(container.querySelector('svg')).toBeNull()
  })

  it('is a drawing in the same place where there is none', () => {
    const { container, getByRole } = render(
      <Picture of={{ kind: 'place', id: NONE }} alt="The Lock-Up" className="cut vign" />,
    )
    expect(getByRole('img', { name: 'The Lock-Up' }).getAttribute('class')).toBe('cut vign')
    expect(container.querySelector('img')).toBeNull()
  })
})

describe('the drawing of a thing without a file', () => {
  it.each(everything)('is there for $kind $id, named where it says something and else hidden', (of) => {
    const { container, getByRole, rerender } = render(<StandIn of={of} alt="What it is" />)
    expect(getByRole('img', { name: 'What it is' }).querySelectorAll('path').length).toBeGreaterThan(2)
    rerender(<StandIn of={of} alt="" />)
    expect(container.querySelector('svg')!.getAttribute('aria-hidden')).toBe('true')
    expect(container.querySelector('[role]')).toBeNull()
  })

  it('is another for each of three members beside each other', () => {
    const drawn = catalogue.crew.slice(0, 3).map(({ id }) => {
      const { container } = render(<StandIn of={{ kind: 'crew', id }} alt="" />)
      // the figures themselves, without the initials, which differ anyway
      return [...container.querySelectorAll('path')].map((path) => path.getAttribute('d')).join()
    })
    expect(new Set(drawn).size).toBe(3)
  })
})

describe('a member’s gifts without pictures', () => {
  it('can each be opened, and all of them from the one mark', () => {
    const traits = ['a', 'b'].map((id) => ({ id: `${NONE}-${id}`, name: `Gift ${id}`, gift: 'g', cost: 'c' }))
    const open = vi.fn()
    const { getByRole } = render(<CardGifts name="Wen" traits={traits} open={open} />)
    for (const name of ['Gift a: gift of Wen', 'Gift b: gift of Wen', /^Gifts: Wen/]) {
      fireEvent.click(getByRole('button', { name }))
    }
    expect(open.mock.calls.map(([, spec]) => spec.label)).toEqual(['Gift: Gift a', 'Gift: Gift b', 'Gifts of Wen'])
  })
})
