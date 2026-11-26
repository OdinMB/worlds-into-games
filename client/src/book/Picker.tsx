// The picker: a pasted sand placard that opens on the chip or action that asked for it, lists
// its options (a picture or a diamond each, the chosen one marked, the disabled ones faded), and
// moves by keyboard as the prototype's does. Escape or a click outside closes it.

import { useEffect, useLayoutEffect, useRef, type KeyboardEvent, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

import { nextFocus, placePicker } from './picker'

export interface PickerOption {
  key: string
  label: string
  sub?: string
  /** A 30px picture; a diamond when there is none. */
  picture?: ReactNode
  chosen?: boolean
  disabled?: boolean
}

interface PickerProps {
  anchor: HTMLElement
  title: string
  options: PickerOption[]
  onChoose: (index: number) => void
  /** Closes the picker; `refocus` returns focus to the anchor. */
  onClose: (refocus: boolean) => void
}

export function Picker({ anchor, title, options, onChoose, onClose }: PickerProps) {
  const ref = useRef<HTMLDivElement>(null)

  // Placed below, above or beside the anchor, and again whenever the viewport changes (phones
  // resize as the address bar moves).
  useLayoutEffect(() => {
    const element = ref.current
    if (element === null) return
    const place = () => {
      const at = placePicker(
        anchor.getBoundingClientRect(),
        { width: element.offsetWidth, height: element.offsetHeight },
        { width: window.innerWidth, height: window.innerHeight },
      )
      element.style.left = `${at.left}px`
      element.style.top = `${at.top}px`
    }
    place()
    window.addEventListener('resize', place)
    return () => window.removeEventListener('resize', place)
  }, [anchor, options])

  // Focus starts on the chosen option, else the first.
  useLayoutEffect(() => {
    const element = ref.current
    const first =
      element?.querySelector<HTMLElement>('.opt[aria-pressed="true"]') ??
      element?.querySelector<HTMLElement>('.opt')
    first?.focus({ preventScroll: true })
  }, [])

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

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === 'Escape') {
      event.preventDefault()
      onClose(true)
      return
    }
    const buttons = [...(ref.current?.querySelectorAll<HTMLElement>('.opt') ?? [])]
    const index = buttons.findIndex((button) => button === document.activeElement)
    const next = nextFocus(index, buttons.length, event.key, event.shiftKey)
    if (next === null) return
    event.preventDefault()
    buttons[next]?.focus()
  }

  return createPortal(
    <div
      ref={ref}
      className="picker"
      role="dialog"
      aria-modal="false"
      aria-label={title}
      onKeyDown={onKeyDown}
    >
      <div className="pp">
        <div className="pk-h">
          <span className="lab">{title}</span>
        </div>
        <ul className="pk-list">
          {options.map((option, index) => (
            <li key={option.key}>
              <button
                type="button"
                className="opt"
                aria-pressed={option.chosen ?? false}
                aria-disabled={option.disabled || undefined}
                onClick={() => {
                  if (!option.disabled) onChoose(index)
                }}
              >
                {option.picture ? (
                  <span className="opic">{option.picture}</span>
                ) : (
                  <i className="omark" aria-hidden="true" />
                )}
                <span className="ot">
                  <span className="on">{option.label}</span>
                  {option.sub && (
                    <>
                      {' '}
                      <span className="os">{option.sub}</span>
                    </>
                  )}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>,
    document.body,
  )
}
