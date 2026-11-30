// Keeping a keyboard or screen-reader user's place when the control they are on gives way: a
// foot's ticket that becomes another element (Go on becoming the teller's line, or Read on, a
// link). A control that leaves while it has focus hands focus to the one that replaces it, so focus
// never falls to the page's body. A ref's cleanup runs before its element leaves the page, while
// it still has focus.

import { useCallback, useLayoutEffect, useRef } from 'react'

/** A callback ref for a control, run with the control and returning the cleanup run as it leaves. */
export type FocusRef = (element: HTMLElement | null) => (() => void) | undefined

/** The ref for a page's control that carries focus: a control in its place that leaves while
 * focused hands focus to the one that replaces it. */
export function useCarriedFocus(): { carry: FocusRef } {
  const carrier = useRef<HTMLElement | null>(null)
  const owed = useRef(false)

  const carry = useCallback<FocusRef>((element) => {
    if (element === null) return undefined
    carrier.current = element
    return () => {
      if (document.activeElement === element) owed.current = true
      if (carrier.current === element) carrier.current = null
    }
  }, [])

  // After each render's refs are set: focus a control left owes goes to the carrier, unless the
  // reader has moved it elsewhere meanwhile.
  useLayoutEffect(() => {
    if (!owed.current) return
    const lost = document.activeElement === null || document.activeElement === document.body
    if (lost && carrier.current?.isConnected) carrier.current.focus({ preventScroll: true })
    owed.current = false
  })

  return { carry }
}
