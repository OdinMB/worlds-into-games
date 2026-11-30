import { describe, expect, it } from 'vitest'

import { goesOnClick, goesOnKey, type Asked, type Click, type KeyPress } from './advanceInput'

/** A target inside the elements these selectors name: asked for a selector list, it finds an
 * ancestor when any selector in the list is one of them. */
function inside(...selectors: string[]): Asked {
  const within = new Set(selectors)
  return {
    closest: (selector) =>
      selector.split(',').some((part) => within.has(part.trim())) ? {} : null,
  }
}

/** An element inside nothing the book asks about, such as the body. */
function element(tagName: string): Asked {
  return { closest: () => null, tagName }
}

const onPage = inside('.pages')

type Pressed = KeyPress & { target: Asked | null }
type Clicked = Click & { target: Asked | null }

/** A key press and the element it lands on, as the listener passes them. */
function keyGoesOn({ target, ...event }: Pressed): boolean {
  return goesOnKey(event, target)
}

function clickGoesOn({ target, ...event }: Clicked, selection: { isCollapsed: boolean } | null): boolean {
  return goesOnClick(event, target, selection)
}

function press(change: Partial<Pressed> = {}): Pressed {
  return {
    key: ' ',
    repeat: false,
    altKey: false,
    ctrlKey: false,
    metaKey: false,
    shiftKey: false,
    defaultPrevented: false,
    target: onPage,
    ...change,
  }
}

function click(change: Partial<Clicked> = {}): Clicked {
  return {
    button: 0,
    altKey: false,
    ctrlKey: false,
    metaKey: false,
    shiftKey: false,
    defaultPrevented: false,
    target: onPage,
    ...change,
  }
}

const collapsed = { isCollapsed: true }

describe('goesOnKey', () => {
  it('goes on with Space or Enter on the pages', () => {
    expect(keyGoesOn(press({ key: ' ' }))).toBe(true)
    expect(keyGoesOn(press({ key: 'Enter' }))).toBe(true)
  })

  it('goes on with no other key, nor a repeat, a modifier or a press already handled', () => {
    expect(keyGoesOn(press())).toBe(true)
    expect(keyGoesOn(press({ key: 'a' }))).toBe(false)
    expect(keyGoesOn(press({ key: 'Tab' }))).toBe(false)
    expect(keyGoesOn(press({ repeat: true }))).toBe(false)
    expect(keyGoesOn(press({ altKey: true }))).toBe(false)
    expect(keyGoesOn(press({ ctrlKey: true }))).toBe(false)
    expect(keyGoesOn(press({ metaKey: true }))).toBe(false)
    expect(keyGoesOn(press({ shiftKey: true }))).toBe(false)
    expect(keyGoesOn(press({ defaultPrevented: true }))).toBe(false)
  })

  it('leaves a key to the control or picker it is pressed in', () => {
    expect(keyGoesOn(press({ target: inside('.pages', 'button') }))).toBe(false)
    expect(keyGoesOn(press({ target: inside('.pages', 'a[href]') }))).toBe(false)
    expect(keyGoesOn(press({ target: inside('.pages', '[role="tab"]') }))).toBe(false)
    expect(keyGoesOn(press({ target: inside('.pages', '.picker') }))).toBe(false)
    expect(keyGoesOn(press({ target: inside('.pages') }))).toBe(true)
  })

  it('goes on with nothing focused, or the body, but not with focus outside the pages', () => {
    expect(keyGoesOn(press({ target: null }))).toBe(true)
    expect(keyGoesOn(press({ target: element('BODY') }))).toBe(true)
    expect(keyGoesOn(press({ target: element('HTML') }))).toBe(true)
    expect(keyGoesOn(press({ target: element('DIV') }))).toBe(false)
  })
})

describe('goesOnClick', () => {
  it('goes on with a plain click on the page', () => {
    expect(clickGoesOn(click(), null)).toBe(true)
    expect(clickGoesOn(click(), collapsed)).toBe(true)
  })

  it('goes on with no click but a primary one, unmodified and not already handled', () => {
    expect(clickGoesOn(click(), collapsed)).toBe(true)
    expect(clickGoesOn(click({ button: 1 }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ button: 2 }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ altKey: true }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ ctrlKey: true }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ metaKey: true }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ shiftKey: true }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ defaultPrevented: true }), collapsed)).toBe(false)
  })

  it('leaves a click to the control or picker it lands in, and ignores one outside the pages', () => {
    expect(clickGoesOn(click({ target: inside('.pages') }), collapsed)).toBe(true)
    expect(clickGoesOn(click({ target: inside('.pages', 'button') }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ target: inside('.pages', 'label') }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ target: inside('.pages', '.picker') }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ target: inside() }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ target: element('BODY') }), collapsed)).toBe(false)
    expect(clickGoesOn(click({ target: null }), collapsed)).toBe(false)
  })

  it('does not go on with a click that ends a text selection', () => {
    expect(clickGoesOn(click(), collapsed)).toBe(true)
    expect(clickGoesOn(click(), { isCollapsed: false })).toBe(false)
  })
})
