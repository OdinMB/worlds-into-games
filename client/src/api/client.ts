// The API's routes (server/src/worlds_into_games/api/runs.py), on the client's own origin. Every
// request waits for the server to be awake (awake.ts) and is sent once: one whose answer is lost is
// never sent again by itself, since a Set out the server took would be paid for twice (ADR-0050). An
// action is given up, unsent, where the server does not wake within three minutes. Only a telling's
// stream does none of this: it follows on a run just read, and the browser takes it up again by
// itself.

import { words } from '../world/world'
import { heard, lost, wake, wakeBy } from './awake'
import {
  TELLING_EVENT_NAMES,
  type ExchangeRequest,
  type NewRunRequest,
  type PastView,
  type RestActionRequest,
  type RunView,
  type SetOutRequest,
  type TellingEvent,
} from './types'

/** The server refused a request it can explain, with every problem it found and the status it
 * answered with. */
export class Refused extends Error {
  readonly problems: string[]
  readonly status: number

  constructor(problems: string[], status: number) {
    super(problems.join('; '))
    this.problems = problems
    this.status = status
  }
}

/** The app gave no answer: whether it took the request is not known. */
export class Unreachable extends Error {
  constructor() {
    super(words.not_reached)
  }
}

/** The action was given up before it was sent, so the server cannot have taken it. */
export class Unsent extends Unreachable {}

/** The words to show for a failed request: the server's problems, else the error's message. */
export function wordsOf(error: unknown): string[] {
  if (error instanceof Refused) return error.problems
  return [error instanceof Error ? error.message : String(error)]
}

/** What a refusal says: its problems, or its detail, or its status line where it has neither. */
function problemsOf(response: Response, body: unknown): string[] {
  if (typeof body === 'object' && body !== null) {
    if ('problems' in body && Array.isArray(body.problems)) return body.problems.map(String)
    if ('detail' in body) {
      const detail = body.detail
      if (typeof detail === 'string') return [detail]
      if (Array.isArray(detail)) {
        return detail.map((d: unknown) =>
          typeof d === 'object' && d !== null && 'msg' in d ? String(d.msg) : String(d),
        )
      }
    }
  }
  return [`${response.status} ${response.statusText}`]
}

/** How long a request may go unanswered. */
const ANSWER_MS = 30_000

/** Sends one request and reads the app's answer; null where the app gave none. Only the app
 * answers in JSON: a page of the host's, a bare error, a dropped connection and a silence are all
 * no answer. */
async function ask(
  path: string,
  init?: RequestInit,
): Promise<{ response: Response; body: unknown } | null> {
  try {
    const response = await fetch(path, {
      ...init,
      headers: { 'Content-Type': 'application/json' },
      cache: 'no-store',
      signal: AbortSignal.timeout(ANSWER_MS),
    })
    if (!response.headers.get('Content-Type')?.includes('json')) return null
    const body: unknown = await response.json()
    return { response, body }
  } catch {
    return null
  }
}

/** How long an action may wait for the server to wake, which takes about a minute. Without an end, a
 * Set out pressed offline would go out hours later and be paid for with nobody there to read it. */
const PATIENCE_MS = 3 * 60_000

/** The app's answer to a request sent to a server awake. Throws `Refused` with the app's words
 * where it answers with an error, and `Unreachable` where it does not answer. */
async function answered<T>(path: string, init?: RequestInit): Promise<T> {
  const answer = await ask(path, init)
  if (answer === null) {
    lost()
    throw new Unreachable()
  }
  heard()
  const { response, body } = answer
  if (!response.ok) throw new Refused(problemsOf(response, body), response.status)
  return body as T
}

/** Reads something once the server is awake, however long that takes: a read costs nothing, so one
 * that goes out late does no harm. */
async function read<T>(path: string): Promise<T> {
  await wake()
  return answered<T>(path)
}

/** Sends an action once the server is awake. One still waiting when its patience is over is `Unsent`
 * and never goes out; the clock decides, since a sleeping laptop's timers stand still. */
async function send<T>(path: string, body?: unknown): Promise<T> {
  const by = Date.now() + PATIENCE_MS
  if (!(await wakeBy(by)) || Date.now() >= by) throw new Unsent()
  return answered<T>(path, { method: 'POST', body: JSON.stringify(body) })
}

/** Starts a run in this build's world, named in the address since a server from before runs had one would
 * refuse it in the body (ADR-0064). Every later request goes by the run alone. */
export function startRun(request: NewRunRequest): Promise<RunView> {
  return send<RunView>(`/api/runs?world=${import.meta.env.WORLD}`, request)
}

/** The run as the server holds it, or null where it is over for this browser: the app has no such
 * run, or the player left it for a new one. Anything else that keeps it from being read is thrown,
 * as the run may yet be read. */
export async function readRun(runId: string): Promise<RunView | null> {
  try {
    const run = await read<RunView>(`/api/runs/${runId}`)
    return run.end?.reason === 'left' ? null : run
  } catch (error) {
    if (error instanceof Refused && error.status === 404) return null
    throw error
  }
}

/** Takes an action at the resting place; one the server refuses throws `Refused` with its
 * problems (a recon with nothing left hidden among them). */
export function takeAction(runId: string, body: RestActionRequest): Promise<RunView> {
  return send<RunView>(`/api/runs/${runId}/rest/action`, body)
}

/** Has a member hold `item` (a spare, or another walker's), or put theirs down with null; free
 * at any time before the run ends. */
export function exchangeItem(runId: string, member: string, item: string | null): Promise<RunView> {
  const request: ExchangeRequest = { member, item }
  return send<RunView>(`/api/runs/${runId}/exchange`, request)
}

/** Commits the loadout to the threshold at `position`, the one the page shows; a loadout the server
 * refuses, or a run that has gone on from there, throws `Refused`. */
export function setOut(runId: string, position: number, request: SetOutRequest): Promise<RunView> {
  return send<RunView>(`/api/runs/${runId}/set-out?position=${position}`, request)
}

/** Ends the run (the player leaves it to begin a new one); refused while a threshold is told. */
export function endRun(runId: string): Promise<RunView> {
  return send<RunView>(`/api/runs/${runId}/end`)
}

/** A crossed threshold read again, `index` its place in the run's history from 0. */
export function getPast(runId: string, index: number): Promise<PastView> {
  return read<PastView>(`/api/runs/${runId}/history/${index}`)
}

/**
 * Follows the run's telling after its event number `seen` (0: from its first), passing each event
 * on with its number. The browser reconnects by itself, resuming after the last event it saw; a
 * new source is sent the telling from its first event, so those already seen are passed over. The
 * source is closed on `told` or `untold`, and when the server ends it for good (204 once the feed
 * is read, 404 when there is none, or no answer of the app's at all): then `onGone` is called.
 * Returns a function that stops following.
 */
export function followTelling(
  runId: string,
  seen: number,
  onEvent: (event: TellingEvent, id: number) => void,
  onGone: () => void,
): () => void {
  const source = new EventSource(`/api/runs/${runId}/telling`)
  let last = seen
  let finished = false
  for (const name of TELLING_EVENT_NAMES) {
    source.addEventListener(name, (message: MessageEvent<string>) => {
      const id = Number(message.lastEventId)
      if (id <= last) return
      last = id
      const event = { name, data: JSON.parse(message.data) } as TellingEvent
      if (name === 'told' || name === 'untold') {
        finished = true
        source.close()
      }
      onEvent(event, id)
    })
  }
  source.onerror = () => {
    if (source.readyState === EventSource.CLOSED && !finished) {
      source.close()
      onGone()
    }
  }
  return () => {
    finished = true
    source.close()
  }
}
