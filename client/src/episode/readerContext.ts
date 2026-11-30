// The reader, given to the step pages by context: App provides it inside PageTurn's render(frame),
// each frame with the snapshot it carries (ADR-0041, ADR-0045), so a turning frame's pages read the beats as
// they were while the live frame reads them as they are. Only the step pages read it; the router
// (book/Spreads.tsx) passes nothing of it.

import { createContext, useContext } from 'react'

import type { Reading } from './useReader'

export const ReaderContext = createContext<Reading | null>(null)

/** The reader of the frame this page is drawn in. */
export function useReading(): Reading {
  const reading = useContext(ReaderContext)
  if (reading === null) throw new Error('A step page is drawn outside a frame that gives it the reader')
  return reading
}
