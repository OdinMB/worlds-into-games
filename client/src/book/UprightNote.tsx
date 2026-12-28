// The note on a phone held upright, where the book is so small that its pages are cut off: it covers
// the screen, asks to turn the phone, and goes once the screen is turned. The game is played sideways
// on a phone (concept/decisions.md), so nothing puts it away. The game goes on under it, a telling
// under way included, and a screen reader still reaches it there. The note stands beside the app
// (main.tsx), so it is the same whatever the game shows, and it never takes focus.

import './uprightNote.css'

import { useEffect, useState } from 'react'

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
  useEffect(() => {
    const timer = setTimeout(() => setKnown(true), EMPTY_MS)
    return () => clearTimeout(timer)
  }, [])
  return (
    <div className={`upright ${narrow ? 'covers' : ''}`} role="status">
      {narrow && known && (
        <Placard backed dk="pc" rot={-0.8}>
          <p>This book is wider than it is tall. Turn your phone sideways, and it opens whole.</p>
          <p>If nothing turns, your phone’s rotation is locked.</p>
        </Placard>
      )}
    </div>
  )
}
