// The note on a phone held upright, where the book is so small that its row of tabs runs off the
// screen's left edge: a placard on the desk above the book that asks to turn the phone. It stops
// nothing, since some phones cannot turn: the game goes on under it, it goes once the screen is
// turned, and its ticket puts it away for the visit, which this page alone remembers. It stands
// beside the app (main.tsx), so whatever the game shows, the crew pick and the run's end included,
// the note and its answer are the same. It never takes focus; it comes first in the page, for the
// Tab key.

import './uprightNote.css'

import { useEffect, useState } from 'react'

import { Ticket } from './controls'
import { Placard } from './paper'
import { useMedia } from './useMedia'

/** A touch screen held upright and too narrow for the tabs. Measured with all seven of them, a
 * resting place's included: from 613px wide the row fits whole; below, its last label breaks in two
 * and is cut off, and below 532px its first tab runs off the screen. A narrow window on a desktop
 * cannot be turned, so it is not asked. */
const TOO_NARROW = '(orientation: portrait) and (max-width: 612px) and (pointer: coarse)'

/** How long the note's region stands empty first: a screen reader tells what comes into a region it
 * knows, and may pass over one that arrives with its words. */
const EMPTY_MS = 500

export function UprightNote() {
  const narrow = useMedia(TOO_NARROW)
  const [known, setKnown] = useState(false)
  const [dismissed, setDismissed] = useState(false)
  useEffect(() => {
    const timer = setTimeout(() => setKnown(true), EMPTY_MS)
    return () => clearTimeout(timer)
  }, [])
  return (
    <div className="upright" role="status">
      {narrow && known && !dismissed && (
        <Placard backed dk="pc" rot={-0.8}>
          <p>This book is wider than it is tall. Turn your phone sideways, and it opens whole.</p>
          <Ticket onClick={() => setDismissed(true)}>Keep it upright</Ticket>
        </Placard>
      )}
    </div>
  )
}
