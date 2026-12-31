// The picker: a pasted sand placard that opens on the chip or action that asked for it, lists
// its options (a picture or a diamond each, small icons beside it where an option has them, the
// chosen one marked, the disabled ones faded and the subdued ones faded less, still choosable),
// and moves by keyboard as the prototype's does. Under its title it may say in a line what the
// chip holds (a loadout card's item, its description), the words its tip shows on hover, so a tap
// reaches them too (ADR-0039). Its placement and closing are the popover's.

import type { KeyboardEvent, ReactNode } from 'react'

import { nextFocus } from './pickerLayout'
import { Popover } from './Popover'

export interface PickerOption {
  key: string
  label: string
  sub?: string
  /** A 30px picture; a diamond when there is none. */
  picture?: ReactNode
  /** Small icons beside the picture, decoration only: the sub line says the same in words. */
  marks?: ReactNode
  /** What the option brings, under its lines (a member's gifts). A picker with such options is wider. */
  brings?: ReactNode
  chosen?: boolean
  disabled?: boolean
  /** Faded but still choosable: an option that takes something from elsewhere (a member on
   * another card, who moves). */
  subdued?: boolean
}

interface PickerProps {
  anchor: HTMLElement
  title: string
  /** A line under the title on what the chip holds; nothing to choose. */
  about?: ReactNode
  options: PickerOption[]
  onChoose: (index: number) => void
  /** Closes the picker; `refocus` returns focus to the anchor. */
  onClose: (refocus: boolean) => void
}

/** Focus starts on the chosen option, else the first. */
const FOCUS = ['.opt[aria-pressed="true"]', '.opt'] as const

function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
  const buttons = [...event.currentTarget.querySelectorAll<HTMLElement>('.opt')]
  const index = buttons.findIndex((button) => button === document.activeElement)
  const next = nextFocus(index, buttons.length, event.key, event.shiftKey)
  if (next === null) return
  event.preventDefault()
  buttons[next]?.focus()
}

export function Picker({ anchor, title, about, options, onChoose, onClose }: PickerProps) {
  return (
    <Popover anchor={anchor} label={title} focus={FOCUS} onClose={onClose} onKeyDown={onKeyDown}>
      <div className="pp">
        <div className="pk-h">
          <span className="lab">{title}</span>
        </div>
        {about && <p className="pk-about">{about}</p>}
        <ul className="pk-list">
          {options.map((option, index) => (
            <li key={option.key}>
              <button
                type="button"
                className={`opt ${option.subdued ? 'subdued' : ''}`}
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
                {option.marks && (
                  <span className="omarks" aria-hidden="true">
                    {option.marks}
                  </span>
                )}
                <span className="ot">
                  <span className="on">{option.label}</span>
                  {option.sub && (
                    <>
                      {' '}
                      <span className="os">{option.sub}</span>
                    </>
                  )}
                  {option.brings}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </Popover>
  )
}
