// The loadout form as the book holds it: one per run and threshold, so that a new threshold starts
// from an empty one and a threshold left untold keeps what was set.

import { useMemo, useState } from 'react'

import type { RunView } from '../api/types'
import { emptyLoadout, reconcile, type LoadoutForm } from './loadout'

/** The form set for the threshold `run` stands before, and how to change it. */
export function useLoadout(run: RunView | null): [LoadoutForm, (form: LoadoutForm) => void] {
  const [held, setHeld] = useState({ threshold: '', form: emptyLoadout })
  const threshold = run === null ? '' : `${run.id}:${run.position}`
  // An exchange, or paying at a resting place with what they carry, can empty a forward member's
  // hand; the form then carries nothing for them.
  const form = useMemo(
    () => reconcile(held.threshold === threshold ? held.form : emptyLoadout, run?.crew ?? []),
    [held, threshold, run],
  )
  return [form, (changed) => setHeld({ threshold, form: changed })]
}
