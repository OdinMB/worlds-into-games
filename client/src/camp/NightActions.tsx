// The night before a threshold as the Challenge spread's left page offers it, under the
// challenge's opening: the watch's lanterns; the two watch jobs, Learn more (a Scout) and Tend, as
// watch-job actions with their workers pinned and what each does; the lines carried from the road
// and the line once the night is over; and what is free tonight: swapping items (the Exchange
// chips on the right page), asking what they remember, and the clue it brought. On a compact book
// the lanterns, the jobs' lines and the clues are left out (whole-only): Learn more's cost says
// how many jobs are left, and the clues are in What the crew know.

import type { JobKind, Night } from '../api/types'
import { crewArt } from '../art'
import { Ticket, WatchAction, type Worker } from '../book/controls'
import { names } from '../book/names'
import { Lanterns } from '../book/paper'
import { reading, type PageArgs } from '../book/spread'
import { canAsk, NIGHT_OVER, walking, workersFor } from './night'
import { crewPicture, giveJob, type WatchPicker } from './watchPicker'

/** The watch's slots as lanterns, lit while free. */
export function Watch({ night }: { night: Night }) {
  return (
    <div className="watch whole-only">
      <div className="lab sec">
        Tonight’s watch{' '}
        <span className="soft">
          · {night.slots} {night.slots === 1 ? 'slot' : 'slots'}
        </span>
      </div>
      <Lanterns slots={night.slots} left={night.jobs_left} />
    </div>
  )
}

/** What the night carries from the road: jobs gained or lost, good words that waive a Tend's
 * item. */
function carried(night: Night): string[] {
  const lines: string[] = []
  const change = night.job_change
  if (change !== 0) {
    const count = Math.abs(change) === 1 ? 'One job' : `${Math.abs(change)} jobs`
    lines.push(`${count} ${change > 0 ? 'more' : 'fewer'} tonight, carried from the road.`)
  }
  if (night.waivers_left > 0) {
    lines.push(
      night.waivers_left === 1
        ? 'A good word waives the item for one Tend tonight.'
        : `Good words waive the item for ${night.waivers_left} Tends tonight.`,
    )
  }
  return lines
}

/** A watch job as its action shows it: its title, its cost, how its worker is named, what it
 * does. */
interface JobAction {
  kind: JobKind
  title: string
  cost: string
  label?: (name: string) => string
  does: string
}

export function NightActions({ data, actions, picker }: PageArgs & { picker: WatchPicker }) {
  const { run, catalogue, busy } = data
  const { night } = run
  const named = names(catalogue)
  const still = reading(data)
  const asking = canAsk(run) && !still
  const lines = carried(night)
  const workers = (kind: JobKind): Worker[] =>
    night.jobs
      .filter((job) => job.kind === kind)
      .map((job) => ({ name: named.crew(job.member), picture: crewArt[job.member] }))
  const jobs: JobAction[] = [
    {
      kind: 'scout',
      title: 'Learn more',
      cost: `spends a watch job · ${night.jobs_left} left tonight`,
      label: (name) => `${name} scouted`,
      does: `Turn one part of ${run.next.challenge.name} face-up.`,
    },
    {
      kind: 'tend',
      title: 'Tend',
      cost: 'spends a watch job',
      does: 'Turn a wound into a scar. Costs an item too.',
    },
  ]

  function ask(anchor: HTMLElement) {
    const members = walking(run)
    picker.toggle(anchor, {
      title: 'Choose who',
      options: members.map((member) => ({
        key: member.member,
        label: named.crew(member.member),
        sub: named.member(member.member)?.old_trade,
        picture: crewPicture(member.member),
      })),
      onChoose: (index) => void actions.ask(members[index].member),
    })
  }

  return (
    <>
      <div className="jobs">
        {jobs.map(({ kind, title, cost, label, does }) => {
          const on = workers(kind)
          return (
            <div key={kind} className={`job ${on.length ? 'taken' : ''}`} style={{ '--wkn': on.length || 1 }}>
              <WatchAction
                title={title}
                cost={cost}
                workers={on}
                label={label}
                disabled={still || workersFor(run, kind).length === 0}
                busy={busy}
                onClick={(anchor) =>
                  giveJob(picker, anchor, run, named, kind, (request) => {
                    void actions.job(request)
                  })
                }
              />
              <p className="jd whole-only">{does}</p>
            </div>
          )
        })}
      </div>
      {night.closed && <p className="night-over">{NIGHT_OVER}</p>}
      {lines.length > 0 && (
        <div className="carried">
          {lines.map((line) => (
            <p key={line}>{line}</p>
          ))}
        </div>
      )}
      <div className="free">
        {!still && (
          <>
            Free tonight: swap items
            {asking && (
              <>
                {' · '}
                <Ticket disabled={busy} onClick={ask}>
                  Ask what they remember
                </Ticket>
              </>
            )}
          </>
        )}
        {run.next.clues.map((clue) => (
          <span key={clue.wording} className="clue whole-only">
            {named.crew(clue.member)} remembers: “{clue.wording}”
          </span>
        ))}
        {!still && !asking && night.asked === null && !night.closed && (
          <span className="clue">Nothing is left to ask about.</span>
        )}
      </div>
    </>
  )
}
