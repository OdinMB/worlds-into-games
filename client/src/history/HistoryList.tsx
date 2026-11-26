import type { Catalogue, HistoryEntry } from '../api/types'
import { JobLine } from '../camp/JobLine'

/** The road so far, one entry per crossed threshold: what the crew gained, lost and spent there,
 * who stayed behind, and the night before it. Plain; milestone 3 dresses it. */
export function HistoryList({
  history,
  catalogue,
}: {
  history: HistoryEntry[]
  catalogue: Catalogue
}) {
  const crewName = new Map(catalogue.crew.map((member) => [member.id, member.name]))
  if (history.length === 0) return <p className="italic">No threshold crossed yet.</p>
  return (
    <ol className="space-y-3">
      {history.map((entry) => (
        <li key={entry.index} className="space-y-1">
          <h3 className="font-bold">
            {entry.index + 1}. {entry.name}
          </h3>
          {(entry.jobs.length > 0 || entry.clues.length > 0) && (
            <ul className="list-disc pl-5 text-sm">
              {entry.jobs.map((job) => (
                <li key={job.member}>
                  <JobLine job={job} catalogue={catalogue} />
                </li>
              ))}
              {entry.clues.map((clue) => (
                <li key={clue.wording}>
                  {crewName.get(clue.member) ?? clue.member} remembered: “{clue.wording}”
                </li>
              ))}
            </ul>
          )}
          {entry.gained.map((line) => (
            <p key={`gained:${line}`}>Gained: {line}</p>
          ))}
          {entry.lost.map((line) => (
            <p key={`lost:${line}`} className="text-terracotta">
              Lost: {line}
            </p>
          ))}
          {entry.spent.length > 0 && <p>Given up: {entry.spent.join(', ')}</p>}
          {entry.stayed_behind.map((member) => (
            <p key={member}>{crewName.get(member) ?? member} stayed behind.</p>
          ))}
        </li>
      ))}
    </ol>
  )
}
