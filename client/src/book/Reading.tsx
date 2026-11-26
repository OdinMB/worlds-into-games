// The reading: the picker's pasted placard holding words to read and nothing to choose, opened
// from a chip where a page has more to say than it has room for (what the crew know, a member's
// gifts and wounds). Focus goes onto its words, so the keyboard can scroll them where they are
// taller than the screen; Escape gives focus back to the chip.

import type { KeyboardEvent, ReactNode } from 'react'

import { Popover } from './Popover'

interface ReadingProps {
  anchor: HTMLElement
  /** The reading's accessible name. */
  label: string
  /** Its words, with their own heading. */
  children: ReactNode
  onClose: (refocus: boolean) => void
}

const FOCUS = ['.pp'] as const

/** Nothing in it to move to: focus stays on its words until it closes, as in the picker. */
function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
  if (event.key === 'Tab') event.preventDefault()
}

export function Reading({ anchor, label, children, onClose }: ReadingProps) {
  return (
    <Popover
      anchor={anchor}
      label={label}
      className="reading"
      focus={FOCUS}
      onClose={onClose}
      onKeyDown={onKeyDown}
    >
      <div className="pp" tabIndex={-1}>
        {children}
      </div>
    </Popover>
  )
}
