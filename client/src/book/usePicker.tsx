// One page's popover: which is open, on which anchor, and what it holds: a picker, where choosing
// an option acts, a reading, which only shows words, or controls, which stay open while they are
// set. A choice may open the next picker on the same anchor (a rest action's payment, then whose
// wound), so choosing closes first and then acts, with the small sound of a choice. Only a live page
// shows its popover.

import { useEffect, useRef, useState, type ReactNode } from 'react'

import { player } from '../audio/player'
import { ControlsPopover } from './ControlsPopover'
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

/** Things to set, each acting by itself. */
export interface ControlsSpec {
  label: string
  controls: ReactNode
}

type Spec = PickerSpec | ReadingSpec | ControlsSpec

interface Open {
  id: number
  anchor: HTMLElement
  spec: Spec
}

/** Opens the popover on `anchor`, or closes it when it is already open there. */
export type Toggle = (anchor: HTMLElement, spec: Spec) => void

/** A `Toggle` that only opens readings. */
export type OpenReading = (anchor: HTMLElement, spec: ReadingSpec) => void

/** Focus back on the chip that opened a popover, or, where that chip has left the page meanwhile
 * (the wait's *While they wait* once the step's first beat replaces the wait), on the open
 * spread's heading, so focus never falls to the page's body. */
function focusBack(anchor: HTMLElement) {
  const to = anchor.isConnected ? anchor : document.querySelector<HTMLElement>('.pages [data-start]')
  to?.focus({ preventScroll: true })
}

export function usePicker(): {
  toggle: Toggle
  /** Opens the picker on `anchor`, replacing any open one. */
  open: (anchor: HTMLElement, spec: PickerSpec) => void
  picker: ReactNode
} {
  const mode = usePageMode()
  const [state, setState] = useState<Open | null>(null)
  const opened = useRef(0)

  function open(anchor: HTMLElement, spec: Spec) {
    opened.current += 1
    setState({ id: opened.current, anchor, spec })
  }

  function close(refocus: boolean) {
    if (refocus && state !== null) focusBack(state.anchor)
    setState(null)
  }

  function toggle(anchor: HTMLElement, spec: Spec) {
    if (state?.anchor === anchor) close(true)
    else open(anchor, spec)
  }

  function choose(spec: PickerSpec, index: number) {
    if (state === null) return
    setState(null)
    focusBack(state.anchor)
    player.play({ kind: 'choice' })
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
    if ('controls' in spec) {
      return (
        <ControlsPopover key={shown.id} anchor={shown.anchor} label={spec.label} onClose={close}>
          {spec.controls}
        </ControlsPopover>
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

  // The chip a popover is open on says so (aria-expanded), which also hides its cue tag and tip
  // while its words are open below it (book.css). React sets no aria-expanded on a chip, so the
  // attribute is the popover's alone.
  const shownOn = picker === null ? null : (state?.anchor ?? null)
  useEffect(() => {
    if (shownOn === null) return
    shownOn.setAttribute('aria-expanded', 'true')
    return () => shownOn.removeAttribute('aria-expanded')
  }, [shownOn])

  return { toggle, open, picker }
}
