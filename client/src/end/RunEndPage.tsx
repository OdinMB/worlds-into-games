import type { Catalogue, RunView } from '../api/types'
import { Spread } from '../book/Spread'
import { HistoryList } from '../history/HistoryList'

/** The end of a run: which end it was, who still walks, who stayed behind and where, and the
 * road; no score. Plain; milestone 4 gives it the book's spread. */
export function RunEndPage({
  run,
  catalogue,
  onAgain,
}: {
  run: RunView
  catalogue: Catalogue
  onAgain: () => void
}) {
  const crewName = new Map(catalogue.crew.map((member) => [member.id, member.name]))
  const thresholdName = (index: number | null) =>
    run.history.find((entry) => entry.index === index)?.name ?? 'the last threshold'
  const walking = run.crew.filter((member) => member.status !== 'lost')
  const stayed = run.crew.filter((member) => member.status === 'lost')

  const left = (
    <>
      <p className="text-xl">
        {run.end?.reason === 'arrived'
          ? 'The caravan reaches the city before the gates close.'
          : `Too few can walk on. The road ends at ${thresholdName(run.end?.at ?? null)}.`}
      </p>
      <h3 className="font-bold">Still walking</h3>
      <ul>
        {walking.map((member) => (
          <li key={member.member}>{crewName.get(member.member) ?? member.member}</li>
        ))}
      </ul>
      {stayed.length > 0 && (
        <ul>
          {stayed.map((member) => (
            <li key={member.member}>
              {crewName.get(member.member) ?? member.member} stayed behind at{' '}
              {thresholdName(member.lost_at)}
            </li>
          ))}
        </ul>
      )}
      <button
        type="button"
        onClick={onAgain}
        className="rounded bg-terracotta px-4 py-2 text-sand"
      >
        Set out again
      </button>
    </>
  )

  const right = (
    <>
      <h2 className="text-2xl font-bold">The road</h2>
      <HistoryList history={run.history} catalogue={catalogue} />
    </>
  )

  return <Spread left={left} right={right} />
}
