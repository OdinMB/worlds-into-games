// A watch job given through the book's pickers, one choice at a time: who works it, then for a
// Scout which face-down part, for a Tend whose wound and what pays for it. A choice with one
// option is made without asking; a choice no longer offered counts as not made. What each
// picker offers comes from the night's rules (night.ts), so the flow ends only in a request the
// server will take.

import type { JobKind, JobRequest, RunView, SlotName } from '../api/types'
import { patientsFor, tendPayments, walking, whyNot, type WhyNot } from './night'

export interface WatchChoice {
  who?: string
  part?: SlotName
  wound?: { patient: string; wound: string }
  paid?: string
}

/** Every walking member is offered; `why` says why one may not go (shown, not choosable). */
type WhoOption = { choice: 'who'; member: string; why: WhyNot | null }
type PartOption = { choice: 'part'; part: SlotName; label: string }
type WoundOption = { choice: 'wound'; patient: string; wound: string; name: string }
type PaidOption = { choice: 'paid'; item: string }

export type WatchOption = WhoOption | PartOption | WoundOption | PaidOption

export type WatchStep =
  | { picker: { choice: WatchOption['choice']; options: WatchOption[] } }
  | { request: JobRequest }

/** The choice with `option` made; a new worker starts the rest afresh. */
export function withChoice(chosen: WatchChoice, option: WatchOption): WatchChoice {
  switch (option.choice) {
    case 'who':
      return { who: option.member }
    case 'part':
      return { ...chosen, part: option.part }
    case 'wound':
      return { ...chosen, wound: { patient: option.patient, wound: option.wound } }
    case 'paid':
      return { ...chosen, paid: option.item }
  }
}

/** The only option, or the one chosen while it is still offered. */
function pick<T>(options: T[], isChosen: (option: T) => boolean): T | undefined {
  return options.length === 1 ? options[0] : options.find(isChosen)
}

/** The next picker of the job's flow, or the finished request. */
export function watchStep(run: RunView, kind: JobKind, chosen: WatchChoice): WatchStep {
  const who: WhoOption[] = walking(run).map((member) => ({
    choice: 'who',
    member: member.member,
    why: whyNot(run, member.member, kind),
  }))
  const worker = who.find((option) => option.member === chosen.who && option.why === null)
  if (worker === undefined) return { picker: { choice: 'who', options: who } }
  return kind === 'scout' ? scoutStep(run, worker.member, chosen) : tendStep(run, worker.member, chosen)
}

function scoutStep(run: RunView, member: string, chosen: WatchChoice): WatchStep {
  const parts: PartOption[] = (run.next?.face_down ?? []).map((part) => ({
    choice: 'part',
    part: part.slot,
    label: part.label,
  }))
  const part = pick(parts, (option) => option.part === chosen.part)
  if (part === undefined) return { picker: { choice: 'part', options: parts } }
  return { request: { kind: 'scout', member, part: part.part } }
}

function tendStep(run: RunView, member: string, chosen: WatchChoice): WatchStep {
  const wounds: WoundOption[] = patientsFor(run, member).flatMap((patient) =>
    patient.wounds.map((wound) => ({
      choice: 'wound' as const,
      patient: patient.member,
      wound: wound.id,
      name: wound.name,
    })),
  )
  const wound = pick(
    wounds,
    (option) => option.patient === chosen.wound?.patient && option.wound === chosen.wound.wound,
  )
  if (wound === undefined) return { picker: { choice: 'wound', options: wounds } }
  const tend = { kind: 'tend', member, patient: wound.patient, wound: wound.wound } as const
  const payments = tendPayments(run)
  if (payments.length === 1 && payments[0] === null) return { request: { ...tend, item: null } }
  const paid: PaidOption[] = payments
    .filter((item): item is string => item !== null)
    .map((item) => ({ choice: 'paid', item }))
  const payment = pick(paid, (option) => option.item === chosen.paid)
  if (payment === undefined) return { picker: { choice: 'paid', options: paid } }
  return { request: { ...tend, item: payment.item } }
}
