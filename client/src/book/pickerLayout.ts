// Where a picker opens and how the keyboard moves within it, as the style kit's prototype does:
// below its anchor when there is room, else above, else beside, always kept on screen; arrows,
// Home, End and Tab move between its options and wrap.

export interface Box {
  left: number
  top: number
  right: number
  bottom: number
  width: number
  height: number
}

export interface Size {
  width: number
  height: number
}

/** The picker's distance from the viewport's edges. */
const MARGIN = 8

const clamp = (value: number, low: number, high: number) => Math.max(low, Math.min(high, value))

/** The picker's top-left corner for an anchor's box, the picker's size and the viewport's. */
export function placePicker(
  anchor: Box,
  size: Size,
  viewport: Size,
): { left: number; top: number } {
  const m = MARGIN
  let left: number
  let top: number
  if (viewport.height - anchor.bottom >= size.height + m) {
    top = anchor.bottom + 6
    left = anchor.left
  } else if (anchor.top >= size.height + m) {
    top = anchor.top - size.height - 6
    left = anchor.left
  } else {
    top = clamp(anchor.top + anchor.height / 2 - size.height / 2, m, viewport.height - size.height - m)
    left =
      viewport.width - anchor.right >= size.width + m
        ? anchor.right + 8
        : anchor.left - size.width - 8
  }
  return {
    left: clamp(left, m, viewport.width - size.width - m),
    top: Math.max(m, top),
  }
}

/** The option to focus after `key` from option `index` of `count`, or null for a key that does
 * not move. */
export function nextFocus(index: number, count: number, key: string, shift: boolean): number | null {
  const wrap = (i: number) => (i + count) % count
  switch (key) {
    case 'ArrowDown':
      return wrap(index + 1)
    case 'ArrowUp':
      return wrap(index - 1)
    case 'Home':
      return 0
    case 'End':
      return count - 1
    case 'Tab':
      return wrap(index + (shift ? -1 : 1))
    default:
      return null
  }
}
