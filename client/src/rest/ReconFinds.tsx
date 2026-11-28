// What recon turned up at a threshold, as the book lists it wherever the crew read it (What the
// crew know on the Challenge spread, Heard of the road ahead on the Resting place spread): each
// part turned face-up, by its label, then each clue, with the resting place it was heard at. The
// items go inside the caller's `.known` list.

import type { Ahead } from '../api/types'

export function ReconFinds({ finds }: { finds: Pick<Ahead, 'face_up' | 'clues'> }) {
  return (
    <>
      {finds.face_up.map((part) => (
        <li key={part.slot}>
          <span className="lab">{part.label}:</span> {part.facts}
        </li>
      ))}
      {finds.clues.map((clue) => (
        <li key={clue.wording}>
          <span className="lab">Heard at {clue.place}:</span> <em>“{clue.wording}”</em>
        </li>
      ))}
    </>
  )
}
