// Whether a key press or a click on the book means "go on": Space or Enter, or a plain click, on
// the open spread's pages, belonging to no control, picker or reading, and not ending a text
// selection; and the listener that goes on with them while a step spread is open. A control keeps
// its own Space and Enter, so Read on, Go on and the tabs fire once, natively. The heading a page
// turn focuses has `tabindex="-1"`, is no control, and goes on.

import { useEffect, useEffectEvent } from 'react'

/** The elements that answer a key or a click of their own. */
const INTERACTIVE =
  'a[href], button, input, select, textarea, summary, label, [role="button"], [role="link"], ' +
  '[role="tab"], [contenteditable="true"], [tabindex]:not([tabindex="-1"])'
/** Pickers and readings, which keep their own keys and clicks. */
const PICKER = '.picker'
/** The open spread's pages. */
const PAGES = '.pages'

/** What the tree can be asked about, as an Element can. */
export interface Asked {
  closest(selector: string): unknown
  tagName?: string
}

/** A key press, as much of a KeyboardEvent as the book reads besides its target. */
export interface KeyPress {
  key: string
  repeat: boolean
  altKey: boolean
  ctrlKey: boolean
  metaKey: boolean
  shiftKey: boolean
  defaultPrevented: boolean
}

/** A click, as much of a MouseEvent as the book reads besides its target. */
export interface Click {
  button: number
  altKey: boolean
  ctrlKey: boolean
  metaKey: boolean
  shiftKey: boolean
  defaultPrevented: boolean
}

function modified(event: Pick<Click, 'altKey' | 'ctrlKey' | 'metaKey' | 'shiftKey'>): boolean {
  return event.altKey || event.ctrlKey || event.metaKey || event.shiftKey
}

/** Whether the target lies on the pages, outside every control, picker and reading. */
function onPage(target: Asked): boolean {
  return (
    target.closest(PAGES) !== null &&
    target.closest(INTERACTIVE) === null &&
    target.closest(PICKER) === null
  )
}

/** Whether a key press on `target` goes on: Space or Enter, not repeated, unmodified and not
 * already handled, with nothing focused, the body focused, or focus on the pages outside any
 * control. */
export function goesOnKey(event: KeyPress, target: Asked | null): boolean {
  if (event.key !== ' ' && event.key !== 'Enter') return false
  if (event.repeat || modified(event) || event.defaultPrevented) return false
  return target === null || target.tagName === 'BODY' || target.tagName === 'HTML' || onPage(target)
}

/** Whether a click on `target` goes on: a plain primary click, not already handled, on the pages
 * outside any control, and not the end of a text selection. */
export function goesOnClick(
  event: Click,
  target: Asked | null,
  selection: { isCollapsed: boolean } | null,
): boolean {
  if (event.button !== 0 || modified(event) || event.defaultPrevented) return false
  if (selection !== null && !selection.isCollapsed) return false
  return target !== null && onPage(target)
}

function asked(target: EventTarget | null): Asked | null {
  return target instanceof Element ? target : null
}

/** While `listening` (a step spread is open), Space, Enter and a plain click on the pages call
 * `goOn`; Space and Enter then do nothing else, so Space never scrolls. */
export function useGoOn(listening: boolean, goOn: () => void): void {
  const onGoOn = useEffectEvent(goOn)
  useEffect(() => {
    if (!listening) return
    const onKey = (event: KeyboardEvent) => {
      if (!goesOnKey(event, asked(event.target))) return
      event.preventDefault()
      onGoOn()
    }
    const onClick = (event: MouseEvent) => {
      if (goesOnClick(event, asked(event.target), window.getSelection())) onGoOn()
    }
    window.addEventListener('keydown', onKey)
    window.addEventListener('click', onClick)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('click', onClick)
    }
  }, [listening])
}
