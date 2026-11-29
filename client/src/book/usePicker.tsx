// One page's popover: which is open, on which anchor, and what it holds: a picker, where choosing
// an option acts, or a reading, which only shows words. A choice may open the next picker on the
// same anchor (a rest action's payment, then whose wound), so choosing closes first and then
// acts. Only a live page shows its popover.

import { useRef, useState, type ReactNode } from 'react'

import { usePageMode } from './pageMode'
import { Picker, type PickerOption } from './Picker'
import { Reading } from './Reading'

export interface PickerSpec {
  title: string
  /** A line under the title on what the chip holds (Picker). */
  about?: ReactNode
  options: PickerOption[]
  onChoose: (index: number) => void
}

/** Words to read, with their own heading; it changes nothing, so it opens while a threshold is
 * told too. */
export interface ReadingSpec {
  label: string
  body: ReactNode
}

interface Open {
  id: number
  anchor: HTMLElement
  spec: PickerSpec | ReadingSpec
}

/** Opens the popover on `anchor`, or closes it when it is already open there. */
export type Toggle = (anchor: HTMLElement, spec: PickerSpec | ReadingSpec) => void

/** A `Toggle` that only opens readings. */
export type OpenReading = (anchor: HTMLElement, spec: ReadingSpec) => void

export function usePicker(): {
  toggle: Toggle
  /** Opens the picker on `anchor`, replacing any open one. */
  open: (anchor: HTMLElement, spec: PickerSpec) => void
  picker: ReactNode
} {
  const mode = usePageMode()
  const [state, setState] = useState<Open | null>(null)
  const opened = useRef(0)

  function open(anchor: HTMLElement, spec: PickerSpec | ReadingSpec) {
    opened.current += 1
    setState({ id: opened.current, anchor, spec })
  }

  function close(refocus: boolean) {
    if (refocus) state?.anchor.focus({ preventScroll: true })
    setState(null)
  }

  function toggle(anchor: HTMLElement, spec: PickerSpec | ReadingSpec) {
    if (state?.anchor === anchor) close(true)
    else open(anchor, spec)
  }

  function choose(spec: PickerSpec, index: number) {
    if (state === null) return
    setState(null)
    state.anchor.focus({ preventScroll: true })
    spec.onChoose(index)
  }

  function popover(shown: Open) {
    const { spec } = shown
    if ('body' in spec) {
      return (
        <Reading key={shown.id} anchor={shown.anchor} label={spec.label} onClose={close}>
          {spec.body}
        </Reading>
      )
    }
    return (
      <Picker
        key={shown.id}
        anchor={shown.anchor}
        title={spec.title}
        about={spec.about}
        options={spec.options}
        onChoose={(index) => choose(spec, index)}
        onClose={close}
      />
    )
  }

  const picker = state !== null && mode === 'live' ? popover(state) : null

  return { toggle, open, picker }
}
