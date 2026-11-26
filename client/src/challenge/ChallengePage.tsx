import type { Catalogue, JobRequest, RunView, ThresholdView } from '../api/types'
import { pictureArt } from '../art'
import { NIGHT_OVER, ScoutForm } from '../camp/JobForms'

interface Props {
  threshold: ThresholdView
  run: RunView
  catalogue: Catalogue
  busy: boolean
  onJob: (request: JobRequest) => void
}

/** The left page before a threshold: the challenge, its conditions, and what the crew know of
 * it (rumours, clues, parts face-up), with Learn more for the parts still face-down. */
export function ChallengePage({ threshold, run, catalogue, busy, onJob }: Props) {
  const { challenge } = threshold
  const plate = pictureArt(challenge.picture)
  const crewName = new Map(catalogue.crew.map((member) => [member.id, member.name]))
  return (
    <>
      <p className="text-sm">
        Threshold {threshold.index + 1} of {run.road_length}
      </p>
      <h2 className="text-3xl font-bold">{challenge.name}</h2>
      {plate && <img src={plate} alt="" className="max-h-64 w-full object-contain" />}
      <p>{challenge.opening}</p>
      <ul className="list-disc pl-5">
        {challenge.signs.map((sign) => (
          <li key={sign}>{sign}</li>
        ))}
      </ul>
      <p className="italic">{challenge.stakes}</p>
      <h3 className="font-bold">Here and now</h3>
      <ul className="space-y-1">
        {threshold.conditions.map((condition) => (
          <li key={condition.id}>
            <span className="font-bold">{condition.name}.</span> {condition.description}
          </li>
        ))}
      </ul>
      <h3 className="font-bold">What the crew know</h3>
      <ul className="space-y-1">
        {threshold.rumours.map((rumour) => (
          <li key={rumour}>Heard on the road: “{rumour}”</li>
        ))}
        {threshold.clues.map((clue) => (
          <li key={clue.wording}>
            {crewName.get(clue.member) ?? clue.member} remembers: “{clue.wording}”
          </li>
        ))}
        {threshold.face_up.map((part) => (
          <li key={part.slot}>
            <span className="font-bold">{part.label}:</span> {part.facts}
          </li>
        ))}
      </ul>
      {threshold.face_down.length > 0 && (
        <>
          <p>Still face-down: {threshold.face_down.map((part) => part.label).join(', ')}.</p>
          {run.night?.closed ? (
            <p className="italic">{NIGHT_OVER}</p>
          ) : (
            <ScoutForm run={run} catalogue={catalogue} busy={busy} onJob={onJob} />
          )}
        </>
      )}
    </>
  )
}
