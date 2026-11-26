import { useState } from 'react'

import type { Catalogue, JobRequest, Member, Night, RunView } from '../api/types'
import { Spread } from '../book/Spread'
import { ExchangeControl } from './ExchangeControl'
import { JobLine } from './JobLine'
import { NIGHT_OVER, ScoutForm, TendForm } from './JobForms'
import { canAsk } from './night'

interface Props {
  run: RunView
  night: Night
  catalogue: Catalogue
  busy: boolean
  problems: string[]
  onJob: (request: JobRequest) => void
  onAsk: (member: string) => void
  onExchange: (member: string, item: string | null) => void
}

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

function CrewLine({ member, catalogue }: { member: Member; catalogue: Catalogue }) {
  const name = catalogue.crew.find((m) => m.id === member.member)?.name ?? member.member
  const item = catalogue.items.find((i) => i.id === member.item)?.name ?? member.item
  return (
    <>
      <span className="font-bold">{name}</span> ({member.status}
      {item && `, holds the ${item}`})
      {member.wounds.length > 0 && ` · wounded: ${member.wounds.map((w) => w.name).join(', ')}`}
      {member.scars.length > 0 && ` · scars: ${member.scars.map((s) => s.name).join(', ')}`}
    </>
  )
}

/** The Camp spread at the night: the crew and their exchanges on the left; on the right the
 * camp, its jobs, and what is free tonight. Plain; milestone 3 dresses it. */
export function CampPage(props: Props) {
  const { run, night, catalogue, busy, problems, onJob, onAsk, onExchange } = props
  const [asking, setAsking] = useState('')
  const walking = run.crew.filter((member) => member.status !== 'lost')
  const crewName = new Map(catalogue.crew.map((member) => [member.id, member.name]))
  const labels = new Map((run.next?.face_up ?? []).map((part) => [part.slot, part.label]))
  const asked = walking.find((member) => member.member === asking)?.member ?? null

  const left = (
    <>
      <h2 className="text-2xl font-bold">The crew</h2>
      <ul className="space-y-2">
        {run.crew.map((member) => (
          <li key={member.member} className="space-y-1">
            <p>
              <CrewLine member={member} catalogue={catalogue} />
            </p>
            {member.status !== 'lost' && (
              <ExchangeControl
                run={run}
                catalogue={catalogue}
                member={member.member}
                busy={busy}
                onExchange={onExchange}
              />
            )}
          </li>
        ))}
      </ul>
      <p>
        Spares:{' '}
        {run.spares.length > 0
          ? run.spares.map((id) => catalogue.items.find((i) => i.id === id)?.name ?? id).join(', ')
          : 'none'}
      </p>
    </>
  )

  const right = (
    <>
      <h2 className="text-2xl font-bold">{night.settlement ? 'Settlement' : 'Wild camp'}</h2>
      <p>
        {night.jobs_left} of {night.slots} jobs left tonight.
      </p>
      {carried(night).map((line) => (
        <p key={line}>{line}</p>
      ))}
      {night.jobs.length > 0 && (
        <ul className="list-disc pl-5">
          {night.jobs.map((job) => (
            <li key={job.member}>
              <JobLine job={job} catalogue={catalogue} labels={labels} />
            </li>
          ))}
        </ul>
      )}
      {night.closed ? (
        <p className="italic">{NIGHT_OVER}</p>
      ) : (
        <>
          <h3 className="font-bold">Scout</h3>
          <ScoutForm run={run} catalogue={catalogue} busy={busy} onJob={onJob} />
          <h3 className="font-bold">Tend</h3>
          <TendForm run={run} catalogue={catalogue} busy={busy} onJob={onJob} />
          <h3 className="font-bold">Free tonight: ask what they remember</h3>
        </>
      )}
      {canAsk(run) ? (
        <div className="flex items-center gap-2">
          <select value={asked ?? ''} onChange={(e) => setAsking(e.target.value)} aria-label="Ask">
            <option value="" disabled>
              whom to ask
            </option>
            {walking.map((member) => (
              <option key={member.member} value={member.member}>
                {crewName.get(member.member) ?? member.member}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={busy || asked === null}
            onClick={() => asked && onAsk(asked)}
            className="rounded border border-terracotta px-3 py-1 disabled:opacity-40"
          >
            Ask
          </button>
        </div>
      ) : (
        <ul className="space-y-1">
          {(run.next?.clues ?? []).map((clue) => (
            <li key={clue.wording}>
              {crewName.get(clue.member) ?? clue.member} remembers: “{clue.wording}”
            </li>
          ))}
          {night.asked === null && !night.closed && (
            <li className="italic">Nothing is left to ask about.</li>
          )}
        </ul>
      )}
      {problems.length > 0 && (
        <ul className="text-terracotta">
          {problems.map((problem) => (
            <li key={problem}>{problem}</li>
          ))}
        </ul>
      )}
    </>
  )

  return <Spread left={left} right={right} />
}
