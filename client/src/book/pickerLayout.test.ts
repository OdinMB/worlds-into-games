import { describe, expect, it } from 'vitest'

import { nextFocus, placePicker } from './pickerLayout'

const viewport = { width: 844, height: 390 }
const size = { width: 300, height: 160 }

function rect(left: number, top: number, width = 120, height = 30) {
  return { left, top, width, height, right: left + width, bottom: top + height }
}

function inside(at: { left: number; top: number }) {
  return (
    at.left >= 8 &&
    at.top >= 8 &&
    at.left + size.width <= viewport.width - 8 &&
    at.top + size.height <= viewport.height - 8
  )
}

describe('placePicker', () => {
  it('opens below its anchor when there is room', () => {
    const at = placePicker(rect(100, 40), size, viewport)
    expect(at).toEqual({ left: 100, top: 76 })
  })

  it('opens above when there is no room below', () => {
    const at = placePicker(rect(100, 300), size, viewport)
    expect(at.top + size.height).toBeLessThanOrEqual(300)
    expect(inside(at)).toBe(true)
  })

  it('opens beside when there is room neither below nor above', () => {
    const tall = { width: 300, height: 240 }
    const right = placePicker(rect(100, 150), tall, viewport)
    expect(right.left).toBeGreaterThanOrEqual(220)
    const left = placePicker(rect(600, 150), tall, viewport)
    expect(left.left + tall.width).toBeLessThanOrEqual(600)
  })

  it('stays inside the viewport near its edges', () => {
    for (const anchor of [rect(780, 20), rect(-40, 20), rect(780, 340), rect(0, 360, 40, 30)]) {
      expect(inside(placePicker(anchor, size, viewport))).toBe(true)
    }
  })
})

describe('nextFocus', () => {
  it('wraps on the arrows and on Tab, and Shift+Tab goes back', () => {
    expect(nextFocus(2, 3, 'ArrowDown', false)).toBe(0)
    expect(nextFocus(0, 3, 'ArrowUp', false)).toBe(2)
    expect(nextFocus(1, 3, 'ArrowDown', false)).toBe(2)
    expect(nextFocus(2, 3, 'Tab', false)).toBe(0)
    expect(nextFocus(0, 3, 'Tab', true)).toBe(2)
    expect(nextFocus(2, 3, 'Tab', true)).toBe(1)
  })

  it('jumps with Home and End, and leaves other keys alone', () => {
    expect(nextFocus(1, 4, 'Home', false)).toBe(0)
    expect(nextFocus(1, 4, 'End', false)).toBe(3)
    expect(nextFocus(1, 4, 'Enter', false)).toBeNull()
  })
})
