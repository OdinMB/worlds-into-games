import { useState } from 'react'

import type { Catalogue, JobRequest, RunView } from '../api/types'
import { patientsFor, tendPayments, workersFor } from './night'

interface Props {
  run: RunView
  catalogue: Catalogue
  busy: boolean
  onJob: (request: JobRequest) => void
}

/** What the night's pages say once the crew have set out from it (an untold threshold). */
export const NIGHT_OVER = 'The night is over; the crew have set out.'

function names(catalogue: Catalogue): Map<string, string> {
  return new Map([
    ...catalogue.crew.map((member) => [member.id, member.name] as const),
    ...catalogue.items.map((item) => [item.id, item.name] as const),
  ])
}

/** Send a member to scout a face-down part of the threshold ahead: a camp job, and Learn more on
 * the Challenge page. A choice no longer offered (the part turned face-up, the member put on a
 * job) counts as not chosen. */
export function ScoutForm({ run, catalogue, busy, onJob }: Props) {
  const [worker, setWorker] = useState('')
  const [part, setPart] = useState('')
  const named = names(catalogue)
  const workers = workersFor(run, 'scout')
  const parts = run.next?.face_down ?? []
  if (workers.length === 0) return <p className="italic">No one is free to scout tonight.</p>
  const who = workers.find((member) => member.member === worker)?.member ?? null
  const what = parts.find((candidate) => candidate.slot === part)?.slot ?? null

  return (
    <div className="flex flex-wrap items-center gap-2">
      <select value={who ?? ''} onChange={(e) => setWorker(e.target.value)} aria-label="Scout">
        <option value="" disabled>
          who scouts
        </option>
        {workers.map((member) => (
          <option key={member.member} value={member.member}>
            {named.get(member.member) ?? member.member}
          </option>
        ))}
      </select>
      <select value={what ?? ''} onChange={(e) => setPart(e.target.value)} aria-label="Part">
        <option value="" disabled>
          which part
        </option>
        {parts.map((candidate) => (
          <option key={candidate.slot} value={candidate.slot}>
            {candidate.label}
          </option>
        ))}
      </select>
      <button
        type="button"
        disabled={busy || who === null || what === null}
        onClick={() => who && what && onJob({ kind: 'scout', member: who, part: what })}
        className="rounded border border-terracotta px-3 py-1 disabled:opacity-40"
      >
        Learn more
      </button>
    </div>
  )
}

/** Send a member to tend a wound into its scar, paid from the spares or waived by a good word. */
export function TendForm({ run, catalogue, busy, onJob }: Props) {
  const [worker, setWorker] = useState('')
  const [patient, setPatient] = useState('')
  const [item, setItem] = useState('')
  const named = names(catalogue)
  const workers = workersFor(run, 'tend')
  if (workers.length === 0) return <p className="italic">No one can tend a wound tonight.</p>
  const who = workers.find((member) => member.member === worker)?.member ?? null
  const wounds = who
    ? patientsFor(run, who).flatMap((p) => p.wounds.map((wound) => ({ patient: p, wound })))
    : []
  const chosen = wounds.find(({ patient: p, wound }) => `${p.member}|${wound.id}` === patient)
  const payments = tendPayments(run)
  const waived = payments.length === 1 && payments[0] === null
  const paid = waived ? null : (payments.find((candidate) => candidate === item) ?? null)

  return (
    <div className="flex flex-wrap items-center gap-2">
      <select value={who ?? ''} onChange={(e) => setWorker(e.target.value)} aria-label="Tender">
        <option value="" disabled>
          who tends
        </option>
        {workers.map((member) => (
          <option key={member.member} value={member.member}>
            {named.get(member.member) ?? member.member}
          </option>
        ))}
      </select>
      <select
        value={chosen ? patient : ''}
        onChange={(e) => setPatient(e.target.value)}
        aria-label="Wound"
        disabled={who === null}
      >
        <option value="" disabled>
          whose wound
        </option>
        {wounds.map(({ patient: p, wound }) => (
          <option key={`${p.member}|${wound.id}`} value={`${p.member}|${wound.id}`}>
            {named.get(p.member) ?? p.member}: {wound.name}
          </option>
        ))}
      </select>
      {waived ? (
        <span>a good word waives the item</span>
      ) : (
        <select value={paid ?? ''} onChange={(e) => setItem(e.target.value)} aria-label="Paid with">
          <option value="" disabled>
            paid with
          </option>
          {payments.map((candidate) =>
            candidate === null ? null : (
              <option key={candidate} value={candidate}>
                {named.get(candidate) ?? candidate}
              </option>
            ),
          )}
        </select>
      )}
      <button
        type="button"
        disabled={busy || who === null || !chosen || (!waived && paid === null)}
        onClick={() =>
          who &&
          chosen &&
          onJob({
            kind: 'tend',
            member: who,
            patient: chosen.patient.member,
            wound: chosen.wound.id,
            item: paid,
          })
        }
        className="rounded border border-terracotta px-3 py-1 disabled:opacity-40"
      >
        Tend
      </button>
    </div>
  )
}
