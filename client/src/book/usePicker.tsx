// One page's picker: which is open, on which anchor, and what choosing an option does. A choice
// may open the next picker on the same anchor (a watch job's who, then which part), so choosing
// closes first and then acts. Only a live page shows its picker.

import { useRef, useState, type ReactNode } from 'react'

import { usePageMode } from './pageMode'
import { Picker, type PickerOption } from './Picker'

export interface PickerSpec {
  title: string
  options: PickerOption[]
  onChoose: (index: number) => void
}

interface Open {
  id: number
  anchor: HTMLElement
  spec: PickerSpec
}

export function usePicker(): {
  /** Opens the picker on `anchor`, or closes it when it is already open there. */
  toggle: (anchor: HTMLElement, spec: PickerSpec) => void
  /** Opens the picker on `anchor`, replacing any open one. */
  open: (anchor: HTMLElement, spec: PickerSpec) => void
  picker: ReactNode
} {
  const mode = usePageMode()
  const [state, setState] = useState<Open | null>(null)
  const opened = useRef(0)

  function open(anchor: HTMLElement, spec: PickerSpec) {
    opened.current += 1
    setState({ id: opened.current, anchor, spec })
  }

  function close(refocus: boolean) {
    if (refocus) state?.anchor.focus({ preventScroll: true })
    setState(null)
  }

  function toggle(anchor: HTMLElement, spec: PickerSpec) {
    if (state?.anchor === anchor) close(true)
    else open(anchor, spec)
  }

  function choose(index: number) {
    if (state === null) return
    setState(null)
    state.anchor.focus({ preventScroll: true })
    state.spec.onChoose(index)
  }

  const picker =
    state !== null && mode === 'live' ? (
      <Picker
        key={state.id}
        anchor={state.anchor}
        title={state.spec.title}
        options={state.spec.options}
        onChoose={choose}
        onClose={close}
      />
    ) : null

  return { toggle, open, picker }
}
