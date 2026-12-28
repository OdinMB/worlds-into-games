// The pasted placard popover the picker, the reading and the controls share: drawn over the page in a
// portal, placed below, above or beside the chip that opened it and kept on screen (again whenever
// the viewport, the scroll or its own size changes), with focus moved into it, and closed by Escape, which
// returns focus to the chip, or by a press anywhere outside it. What it holds is its owner's.

import { useEffect, useLayoutEffect, useRef, type KeyboardEvent, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

import { placePicker } from './pickerLayout'

interface PopoverProps {
  anchor: HTMLElement
  /** The dialog's accessible name. */
  label: string
  className?: string
  /** Where focus goes when it opens: the first of these selectors that matches inside it. A
   * constant, as it is read once. */
  focus: readonly string[]
  /** Closes the popover; `refocus` returns focus to the anchor. */
  onClose: (refocus: boolean) => void
  /** Keys other than Escape; the event's current target is the popover. */
  onKeyDown?: (event: KeyboardEvent<HTMLDivElement>) => void
  children: ReactNode
}

export function Popover({ anchor, label, className = '', focus, onClose, onKeyDown, children }: PopoverProps) {
  const ref = useRef<HTMLDivElement>(null)

  // Phones resize as the address bar moves and scroll a book taller than their screen, and a placard's
  // size settles once its fonts load.
  useLayoutEffect(() => {
    const element = ref.current
    if (element === null) return
    const place = () => {
      // a chip that has left the page (a wait's, once the step opens) keeps its reading where it was
      if (!anchor.isConnected) return
      const at = placePicker(
        anchor.getBoundingClientRect(),
        { width: element.offsetWidth, height: element.offsetHeight },
        { width: window.innerWidth, height: window.innerHeight },
      )
      element.style.left = `${at.left}px`
      element.style.top = `${at.top}px`
    }
    place()
    const resized = new ResizeObserver(place)
    resized.observe(element)
    window.addEventListener('resize', place)
    window.addEventListener('scroll', place, { passive: true })
    return () => {
      resized.disconnect()
      window.removeEventListener('resize', place)
      window.removeEventListener('scroll', place)
    }
  }, [anchor])

  useLayoutEffect(() => {
    const element = ref.current
    const first = focus.map((selector) => element?.querySelector<HTMLElement>(selector)).find(Boolean)
    first?.focus({ preventScroll: true })
  }, [focus])

  useEffect(() => {
    const outside = (event: PointerEvent) => {
      const target = event.target
      if (!(target instanceof Node)) return
      if (ref.current?.contains(target) || anchor.contains(target)) return
      onClose(false)
    }
    document.addEventListener('pointerdown', outside)
    return () => document.removeEventListener('pointerdown', outside)
  }, [anchor, onClose])

  return createPortal(
    <div
      ref={ref}
      className={`picker ${className}`}
      role="dialog"
      aria-modal="false"
      aria-label={label}
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          event.preventDefault()
          onClose(true)
          return
        }
        onKeyDown?.(event)
      }}
    >
      {children}
    </div>,
    document.body,
  )
}
