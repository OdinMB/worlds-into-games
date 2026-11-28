// One action taken at a resting place, as the History says it (rest/words.ts): what a trade
// gained for the spare it paid, whom a tend tended of which wound, what a learn taught, and for a
// recon each find under its line, with its threshold's name.

import type { RestLine as Taken } from '../api/types'
import type { Names } from '../book/names'
import { takenWords } from './words'

export function RestLine({ line, named }: { line: Taken; named: Names }) {
  const { said, finds } = takenWords(line, named)
  return (
    <>
      {said}
      {finds.length > 0 && (
        <ul className="finds">
          {finds.map((find) => (
            <li key={find}>{find}</li>
          ))}
        </ul>
      )}
    </>
  )
}
