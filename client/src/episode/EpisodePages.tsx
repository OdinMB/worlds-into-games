import type { BeatEvent, Catalogue, Consequence, RunView } from '../api/types'
import { beatPictures, crewArt, pictureArt } from '../art'
import { Spread } from '../book/Spread'
import { beginsAgain, type Playback } from './playback'

interface Props {
  playback: Playback
  run: RunView
  catalogue: Catalogue
  onGoOn: () => void
}

type Names = Map<string, string>

function ConsequenceLine({ consequence, names }: { consequence: Consequence; names: Names }) {
  const on = consequence.target ? ` (${names.get(consequence.target) ?? consequence.target})` : ''
  const word =
    consequence.kind === 'gained' ? 'Gained' : consequence.grave ? 'Lost, gravely' : 'Lost'
  return (
    <p className={consequence.kind === 'gained' ? 'font-bold' : 'font-bold text-terracotta'}>
      {word}: {consequence.name}
      {on}
    </p>
  )
}

function Beat({ beat, plate, names }: { beat: BeatEvent; plate: string | undefined; names: Names }) {
  const pictures = beatPictures(beat.pictures, crewArt[beat.actor], plate).slice(0, 2)
  return (
    <li className="flex items-center gap-3">
      {pictures.map((src) => (
        <img key={src} src={src} alt="" className="h-20 w-20 object-contain" />
      ))}
      {/* The line is whole narration or speech, and names its actor itself where it narrates,
          so the actor's name is a caption above it, never the start of its sentence. */}
      <div>
        <p className="text-sm font-bold">{names.get(beat.actor) ?? beat.actor}</p>
        <p>{beat.line}</p>
      </div>
    </li>
  )
}

/** The episode as it is told: its steps with their beats and consequences, then the epilogue,
 * the debrief and the reveal, and "The road goes on". */
export function EpisodePages({ playback, run, catalogue, onGoOn }: Props) {
  const names: Names = new Map<string, string>([
    ...catalogue.crew.map((member) => [member.id, member.name] as const),
    ...catalogue.items.map((item) => [item.id, item.name] as const),
  ])
  if (run.next) names.set(run.next.challenge.id, run.next.challenge.name)
  const plate = run.next ? pictureArt(run.next.challenge.picture) : undefined

  const story = (
    <>
      {run.next && <h2 className="text-3xl font-bold">{run.next.challenge.name}</h2>}
      {beginsAgain(playback) && (
        <p className="italic">The teller loses the thread, and begins again.</p>
      )}
      {playback.status === 'waiting' && <p className="italic">The crew step up…</p>}
      {playback.steps.map((step) => (
        <article key={step.turn} className="space-y-2">
          <h3 className="text-xl font-bold">{step.title}</h3>
          <ol className="space-y-2">
            {step.beats.map((beat, index) => (
              <Beat key={index} beat={beat} plate={plate} names={names} />
            ))}
          </ol>
          {step.consequence && <ConsequenceLine consequence={step.consequence} names={names} />}
        </article>
      ))}
    </>
  )

  const told = playback.told
  const after = told ? (
    <>
      {pictureArt(told.picture) && (
        <img src={pictureArt(told.picture)} alt="" className="max-h-48 w-full object-contain" />
      )}
      <p className="text-lg italic">{told.epilogue}</p>
      <ul className="space-y-1">
        {told.debrief.map((line) => (
          <li key={line.member}>
            <span className="font-bold">{names.get(line.member) ?? line.member}:</span> “{line.line}”
          </li>
        ))}
      </ul>
      <h3 className="font-bold">Turned face-up</h3>
      <dl className="space-y-1">
        {told.reveal.parts.map((part) => (
          <div key={part.slot}>
            <dt className="font-bold">{part.label}</dt>
            <dd>{part.facts}</dd>
          </div>
        ))}
      </dl>
      {told.reveal.hook && (
        <p>
          {told.reveal.hook.line}
          {told.reveal.hook.subject &&
            ` (${names.get(told.reveal.hook.subject) ?? told.reveal.hook.subject})`}
        </p>
      )}
      <ul className="list-disc pl-5">
        {told.reveal.deciding.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <button type="button" onClick={onGoOn} className="rounded bg-terracotta px-4 py-2 text-sand">
        The road goes on
      </button>
    </>
  ) : playback.untold ? (
    <>
      <p>The teller could not tell this threshold. Nothing was gained or lost.</p>
      <button type="button" onClick={onGoOn} className="rounded bg-terracotta px-4 py-2 text-sand">
        Set out again
      </button>
    </>
  ) : null

  return <Spread left={story} right={after} />
}
