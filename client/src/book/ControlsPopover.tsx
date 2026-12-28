// The controls: the picker's pasted placard holding things to set (a switch, sliders, links), which
// stays open while they are set. Focus starts on the first; Tab moves among them, and past either
// end closes the placard and gives focus back to the chip, as Escape does.

import type { FocusEvent, KeyboardEvent, ReactNode } from 'react'

import { Popover } from './Popover'

interface ControlsPopoverProps {
  anchor: HTMLElement
  /** The dialog's accessible name. */
  label: string
  children: ReactNode
  onClose: (refocus: boolean) => void
}

const CONTROLS = 'button, input, a[href]'
const FOCUS = [CONTROLS] as const

export function ControlsPopover({ anchor, label, children, onClose }: ControlsPopoverProps) {
  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key !== 'Tab') return
    const all = [...event.currentTarget.querySelectorAll<HTMLElement>(CONTROLS)]
    if (document.activeElement !== all.at(event.shiftKey ? 0 : -1)) return
    event.preventDefault()
    onClose(true)
  }
  /** Focus gone elsewhere by itself: a browser that passes over links leaves before the last one. */
  function onBlur({ currentTarget, relatedTarget }: FocusEvent<HTMLDivElement>) {
    if (relatedTarget === null || currentTarget.contains(relatedTarget) || anchor.contains(relatedTarget)) return
    onClose(false)
  }
  return (
    <Popover anchor={anchor} label={label} className="setting" focus={FOCUS} onClose={onClose} onKeyDown={onKeyDown}>
      <div className="pp" onBlur={onBlur}>
        {children}
      </div>
    </Popover>
  )
}
