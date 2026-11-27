// The API's routes (server/src/narrative_rogue/api/runs.py), on the client's own origin.

import {
  TELLING_EVENT_NAMES,
  type AskRequest,
  type Catalogue,
  type ExchangeRequest,
  type JobRequest,
  type NewRunRequest,
  type PastView,
  type RunView,
  type SetOutRequest,
  type TellingEvent,
} from './types'

/** The server refused a request it can explain, with every problem it found. */
export class Refused extends Error {
  readonly problems: string[]

  constructor(problems: string[]) {
    super(problems.join('; '))
    this.problems = problems
  }
}

/** The words to show for a failed request: the server's problems, else the error's message. */
export function wordsOf(error: unknown): string[] {
  if (error instanceof Refused) return error.problems
  return [error instanceof Error ? error.message : String(error)]
}

async function problemsOf(response: Response): Promise<string[]> {
  try {
    const body: unknown = await response.json()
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
  } catch {
    // Not JSON: fall through to the status line.
  }
  return [`${response.status} ${response.statusText}`]
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (response.status === 409 || response.status === 422) {
    throw new Refused(await problemsOf(response))
  }
  if (!response.ok) throw new Error(`${path}: ${response.status} ${response.statusText}`)
  return (await response.json()) as T
}

export function getCatalogue(): Promise<Catalogue> {
  return call<Catalogue>('/api/content')
}

export function startRun(request: NewRunRequest): Promise<RunView> {
  return call<RunView>('/api/runs', { method: 'POST', body: JSON.stringify(request) })
}

/** The open run, or null when none is open. */
export async function currentRun(): Promise<RunView | null> {
  const response = await fetch('/api/runs/current')
  if (response.status === 404) return null
  if (!response.ok) throw new Error(`/api/runs/current: ${response.status}`)
  return (await response.json()) as RunView
}

export function getRun(runId: string): Promise<RunView> {
  return call<RunView>(`/api/runs/${runId}`)
}

/** Gives a job at the night; one the server refuses throws `Refused` with its problems. */
export function assignJob(runId: string, request: JobRequest): Promise<RunView> {
  return call<RunView>(`/api/runs/${runId}/night/job`, {
    method: 'POST',
    body: JSON.stringify(request),
  })
}

/** Asks a member at the night what they remember. */
export function askMember(runId: string, member: string): Promise<RunView> {
  const request: AskRequest = { member }
  return call<RunView>(`/api/runs/${runId}/night/ask`, {
    method: 'POST',
    body: JSON.stringify(request),
  })
}

/** Has a member hold `item` (a spare, or another walker's), or put theirs down with null. */
export function exchangeItem(runId: string, member: string, item: string | null): Promise<RunView> {
  const request: ExchangeRequest = { member, item }
  return call<RunView>(`/api/runs/${runId}/night/exchange`, {
    method: 'POST',
    body: JSON.stringify(request),
  })
}

/** Commits the loadout; a loadout the server refuses throws `Refused` with its problems. */
export function setOut(runId: string, request: SetOutRequest): Promise<RunView> {
  return call<RunView>(`/api/runs/${runId}/set-out`, {
    method: 'POST',
    body: JSON.stringify(request),
  })
}

/** Ends the open run (the player leaves it to begin a new one); refused while a threshold is
 * told. */
export function endRun(runId: string): Promise<RunView> {
  return call<RunView>(`/api/runs/${runId}/end`, { method: 'POST' })
}

/** A crossed threshold read again, `index` its place in the run's history from 0. Any failure
 * throws `Refused` with the server's words. */
export async function getPast(runId: string, index: number): Promise<PastView> {
  const response = await fetch(`/api/runs/${runId}/history/${index}`)
  if (!response.ok) throw new Refused(await problemsOf(response))
  return (await response.json()) as PastView
}

/**
 * Follows the run's telling from its first event. The browser reconnects by itself, resuming
 * after the last event it saw. The source is closed on `told` or `untold`, and when the server
 * ends it for good (204 once the feed is read, 404 when there is none): then `onGone` is called,
 * so the page reloads the run. Returns a function that stops following.
 */
export function followTelling(
  runId: string,
  onEvent: (event: TellingEvent) => void,
  onGone: () => void,
): () => void {
  const source = new EventSource(`/api/runs/${runId}/telling`)
  let finished = false
  for (const name of TELLING_EVENT_NAMES) {
    source.addEventListener(name, (message: MessageEvent<string>) => {
      const event = { name, data: JSON.parse(message.data) } as TellingEvent
      if (name === 'told' || name === 'untold') {
        finished = true
        source.close()
      }
      onEvent(event)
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
