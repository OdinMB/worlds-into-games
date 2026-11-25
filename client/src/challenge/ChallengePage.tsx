import type { ThresholdView } from '../api/types'
import { pictureArt } from '../art'

/** The left page before a threshold: the challenge, its conditions, and what the crew heard. */
export function ChallengePage({
  threshold,
  roadLength,
}: {
  threshold: ThresholdView
  roadLength: number
}) {
  const { challenge } = threshold
  const plate = pictureArt(challenge.picture)
  return (
    <>
      <p className="text-sm">
        Threshold {threshold.index + 1} of {roadLength}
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
      {threshold.rumours.length > 0 && (
        <>
          <h3 className="font-bold">What the crew have heard</h3>
          <ul className="space-y-1">
            {threshold.rumours.map((rumour) => (
              <li key={rumour}>“{rumour}”</li>
            ))}
          </ul>
        </>
      )}
    </>
  )
}
