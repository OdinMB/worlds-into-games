// What the night's forms may offer, so the page offers only what the server will take
// (run/night.py): no job and no ask once the crew have set out from the night (it is closed
// after an untold threshold; an exchange stays free); a job only while a slot is left and only
// to a walking member not yet on one; a
// Scout only by a member who is not wounded, of a part still face-down; a Tend paid from the
// spares, or waived while a good word is left, and by a wounded worker only of themselves; one
// ask a night while a part is face-down; and in an exchange, a spare, another walker's item or
// putting one's own down. The server stays the authority.

import type { JobKind, Member, RunView } from '../api/types'

/** One way a member may exchange: take a spare, swap with the walker who holds the item, or put
 * their own item down among the spares. `item` is what the request sends. */
export type ExchangeOption =
  | { kind: 'spare'; item: string }
  | { kind: 'swap'; item: string; holder: string }
  | { kind: 'down'; item: null }

function walking(run: RunView): Member[] {
  return run.crew.filter((member) => member.status !== 'lost')
}

function wounded(member: Member): boolean {
  return member.wounds.length > 0
}

/** Whether the member works a job tonight, and so arrives weary at the threshold. */
export function onJob(run: RunView, member: string): boolean {
  return run.night?.jobs.some((job) => job.member === member) ?? false
}

/** What a Tend may be paid with tonight: nothing (null) while a good word is left to waive the
 * item, else each kind of spare once. */
export function tendPayments(run: RunView): (string | null)[] {
  if (run.night === null) return []
  if (run.night.waivers_left > 0) return [null]
  return [...new Set(run.spares)]
}

/** The patients a worker may tend: themselves only when wounded, else any wounded walker. */
export function patientsFor(run: RunView, worker: string): Member[] {
  const found = walking(run).find((member) => member.member === worker)
  if (found === undefined) return []
  if (wounded(found)) return [found]
  return walking(run).filter(wounded)
}

/** The members who may work a job of this kind tonight. */
export function workersFor(run: RunView, kind: JobKind): Member[] {
  if (run.night === null || run.night.closed || run.next === null || run.night.jobs_left <= 0) {
    return []
  }
  const free = walking(run).filter((member) => !onJob(run, member.member))
  if (kind === 'scout') {
    return run.next.face_down.length > 0 ? free.filter((member) => !wounded(member)) : []
  }
  if (tendPayments(run).length === 0) return []
  return free.filter((member) => patientsFor(run, member.member).length > 0)
}

/** Whether a member may be asked what they remember tonight. */
export function canAsk(run: RunView): boolean {
  return (
    run.night !== null &&
    !run.night.closed &&
    run.night.asked === null &&
    run.next !== null &&
    run.next.face_down.length > 0 &&
    walking(run).length > 0
  )
}

/** What a walking member may come to hold: each kind of spare but what they hold, each other
 * walker's item (unless it is among the spares too, which the server takes first), or nothing. */
export function exchangeOptions(run: RunView, member: string): ExchangeOption[] {
  const self = walking(run).find((m) => m.member === member)
  if (self === undefined) return []
  const spares = new Set(run.spares)
  const options: ExchangeOption[] = [...spares]
    .filter((item) => item !== self.item)
    .map((item) => ({ kind: 'spare', item }))
  const offered = new Set<string>()
  for (const other of walking(run)) {
    const item = other.item
    if (other.member === member || item === null || item === self.item) continue
    if (spares.has(item) || offered.has(item)) continue
    offered.add(item)
    options.push({ kind: 'swap', item, holder: other.member })
  }
  if (self.item !== null) options.push({ kind: 'down', item: null })
  return options
}
