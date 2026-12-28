// Whether the server answers, and waking it (ADR-0050). The host puts the server to sleep after 15
// minutes without a request, and while it wakes a request may be held, refused or answered with a
// page of the host's own. So the server counts as awake for a little less than that after its last
// answer, and once that time is over nothing is sent to it before its health check has answered as
// the app does. The overview and the game ask as soon as they load (site/overview.ts, main.tsx), every
// request but a telling's stream waits on `wake` (client.ts), and pages that say something about the
// wait read `useServer` (useServer.ts).

import { pause } from './pause'

/** The server as a page sees it: it answered last time, it is being asked, or it has kept the page
 * waiting long enough to say so. It may read as ready after the time it counts as awake is over;
 * the next request finds out. */
export type Server = 'ready' | 'asking' | 'waking'

/** What a page says while the server keeps it waiting. */
export const SLOW_TO_STIR = 'The caravan is slow to stir. This can take a minute.'

/** How long the server counts as awake after an answer; the host waits a minute longer. */
const AWAKE_MS = 14 * 60_000
/** How long a page waits before it says so, so that a server awake never flashes a note. */
const SLOW_MS = 1000
const ATTEMPT_MS = 10_000
/** The pauses between attempts; the last repeats without an end. */
const PAUSES_MS = [2000, 3000, 5000, 10_000]

let server: Server = 'asking'
const listeners = new Set<() => void>()

/** When the server last answered, by the clock, which goes on while a laptop sleeps. */
let heardAt: number | null = null

interface Waking {
  done: Promise<void>
  finish: () => void
  /** Turns `asking` into `waking`. */
  slow: ReturnType<typeof setTimeout>
}

/** The one waking under way, which every caller waits on. */
let waking: Waking | null = null
/** The one ping under way. */
let pinging: Promise<void> | null = null

function turn(next: Server): void {
  if (server === next) return
  server = next
  for (const listener of listeners) listener()
}

/** One health check: only the app's own words count, so a page of the host's, an error or a
 * silence is a failed attempt. */
async function healthy(): Promise<boolean> {
  try {
    const response = await fetch('/api/health', {
      cache: 'no-store',
      signal: AbortSignal.timeout(ATTEMPT_MS),
    })
    const body: unknown = await response.json()
    return typeof body === 'object' && body !== null && 'status' in body && body.status === 'ok'
  } catch {
    return false
  }
}

async function poll(mine: Waking): Promise<void> {
  for (let tries = 0; ; tries++) {
    if (await healthy()) return heard()
    if (waking !== mine) return
    await pause(PAUSES_MS[Math.min(tries, PAUSES_MS.length - 1)])
    // some other request was answered meanwhile
    if (waking !== mine) return
  }
}

function startWaking(): Waking {
  let finish = () => {}
  const done = new Promise<void>((resolve) => {
    finish = resolve
  })
  turn('asking')
  return { done, finish, slow: setTimeout(() => turn('waking'), SLOW_MS) }
}

/** Resolves once the server is awake: at once where it answered lately, else when its health check
 * does, however long that takes. It never rejects. */
export function wake(): Promise<void> {
  if (sinceHeard() < AWAKE_MS) return Promise.resolve()
  if (waking === null) {
    waking = startWaking()
    void poll(waking)
  }
  return waking.done
}

/** `wake`, waited on until `by` at the latest, a time by the clock: whether the server is awake. It
 * says so of a server awake already even where `by` is over. */
export function wakeBy(by: number): Promise<boolean> {
  const woken = wake().then(() => true)
  if (by === Infinity) return woken
  let timer: ReturnType<typeof setTimeout> | undefined
  const over = new Promise<boolean>((resolve) => {
    timer = setTimeout(() => resolve(false), Math.max(by - Date.now(), 0))
  })
  return Promise.race([woken, over]).finally(() => clearTimeout(timer))
}

/** Asks for a sign of life even where the server answered lately, which keeps it up, and starts
 * waking it where none comes. */
export function ping(): Promise<void> {
  if (waking !== null) return waking.done
  pinging ??= healthy()
    .then((well) => (well ? heard() : lost()))
    .finally(() => {
      pinging = null
    })
  return pinging
}

/** The app answered a request. */
export function heard(): void {
  heardAt = Date.now()
  if (waking !== null) {
    clearTimeout(waking.slow)
    waking.finish()
    waking = null
  }
  turn('ready')
}

/** A request went without an answer of the app's: the server is woken, with nobody waiting. */
export function lost(): void {
  heardAt = null
  void wake()
}

/** How long ago the server last answered, in milliseconds; `Infinity` where it is not known to
 * have. */
export function sinceHeard(): number {
  return heardAt === null ? Infinity : Date.now() - heardAt
}

/** The server as this page sees it now. */
export function serverNow(): Server {
  return server
}

/** Calls `listener` whenever that changes, until the returned function is called. */
export function subscribeServer(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}
