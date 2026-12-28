import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { member, runView } from '../testing/fixtures'
import { fakeTimeouts, htmlAnswer, jsonAnswer, noAnswer } from '../testing/server'
import { heard, lost, sinceHeard } from './awake'
import { Refused, Unreachable, followTelling, getPast, readRun, setOut, startRun, wordsOf } from './client'

const fetched = vi.fn<typeof fetch>()

beforeEach(() => {
  vi.useFakeTimers()
  fetched.mockReset()
  vi.stubGlobal('fetch', fetched)
  // the server is awake, so a request goes straight out
  heard()
})

afterEach(() => {
  // ends the waking a lost request began
  heard()
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

/** Every request is answered with this. */
function answer(response: () => Response): void {
  fetched.mockImplementation(async () => response())
}

/** The error a request fails with. */
async function failure(request: Promise<unknown>): Promise<unknown> {
  try {
    await request
  } catch (error) {
    return error
  }
  throw new Error('the request did not fail')
}

const run = runView([member('halima')])
const setOutAt = (runId: string) => setOut(runId, 2, { forward: [], rite: null, customs: [] })

describe('a request', () => {
  it('turns a 409 with problems into a refusal carrying each of them and its status', async () => {
    answer(() => jsonAnswer({ problems: ['nobody steps forward', 'the rite is not known'] }, 409))
    const error = await failure(setOutAt('r1'))
    expect(error).toBeInstanceOf(Refused)
    expect(error).toMatchObject({ status: 409 })
    expect(wordsOf(error)).toEqual(['nobody steps forward', 'the rite is not known'])
  })

  it("turns a 422 validation detail into a refusal with each entry's message", async () => {
    const detail = [
      { loc: ['body', 'forward', 0, 'member'], msg: 'String should match pattern', type: 'x' },
      'a bare entry',
    ]
    answer(() => jsonAnswer({ detail }, 422))
    const error = await failure(setOutAt('r1'))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['String should match pattern', 'a bare entry'])
  })

  it('turns a 409 with a string detail into a refusal with that detail', async () => {
    answer(() => jsonAnswer({ detail: 'the threshold is being told' }, 409))
    expect(wordsOf(await failure(setOutAt('r1')))).toEqual(['the threshold is being told'])
  })

  it('words a refusal in JSON that says nothing by its status line', async () => {
    answer(() => jsonAnswer({}, 409, 'Conflict'))
    const error = await failure(setOutAt('r1'))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['409 Conflict'])
  })

  it('takes a 503 in the app’s own words for a refusal by a server that is awake', async () => {
    const words = 'Too many caravans are on the road. Try again another day.'
    answer(() => jsonAnswer({ detail: words }, 503))
    const error = await failure(startRun({ randomize: true }))
    expect(error).toBeInstanceOf(Refused)
    expect(error).toMatchObject({ status: 503 })
    expect(wordsOf(error)).toEqual([words])
    expect(sinceHeard()).toBe(0)
    expect(fetched).toHaveBeenCalledTimes(1)
  })

  it.each<[string, typeof fetch]>([
    ['a refused connection', async () => Promise.reject(new TypeError('Failed to fetch'))],
    ['a page of the host’s with a 200', async () => htmlAnswer(200)],
    ['a 409 that is not JSON', async () => new Response('busy', { status: 409 })],
    ['a plain 500', async () => new Response('Internal Server Error', { status: 500 })],
    [
      'JSON cut short',
      async () => new Response('{"id": "', { headers: { 'Content-Type': 'application/json' } }),
    ],
  ])('takes %s for a server that cannot be reached', async (_, reply) => {
    fetched.mockImplementation(reply)
    expect(await failure(setOutAt('r1'))).toBeInstanceOf(Unreachable)
    expect(sinceHeard()).toBe(Infinity)
  })

  it('gives up a request nobody answers within 30 seconds', async () => {
    fakeTimeouts()
    fetched.mockImplementation((_, init) => noAnswer(init))
    const failed = failure(setOutAt('r1'))
    await vi.advanceTimersByTimeAsync(29_999)
    expect(sinceHeard()).not.toBe(Infinity)
    await vi.advanceTimersByTimeAsync(1)
    expect(await failed).toBeInstanceOf(Unreachable)
  })

  it('is not sent to a server asleep until it has woken', async () => {
    const asked: string[] = []
    let awake = false
    fetched.mockImplementation(async (url) => {
      asked.push(String(url))
      if (!awake) return htmlAnswer()
      return jsonAnswer(url === '/api/health' ? { status: 'ok' } : run)
    })
    lost()
    const answered = setOutAt('r1')
    await vi.advanceTimersByTimeAsync(4000)
    expect(asked).toEqual(['/api/health', '/api/health'])
    awake = true
    await vi.advanceTimersByTimeAsync(10_000)
    expect(await answered).toEqual(run)
    expect(asked.slice(2)).toEqual(['/api/health', '/api/runs/r1/set-out?position=2'])
  })
})

describe('a request to a server that does not wake', () => {
  const MINUTE = 60_000
  /** Every address asked for, by a server asleep until `awake` is set. */
  function sleeper() {
    const seen = { awake: false, asked: new Set<string>() }
    fetched.mockImplementation(async (url) => {
      seen.asked.add(String(url))
      if (!seen.awake) return htmlAnswer()
      return jsonAnswer(url === '/api/health' ? { status: 'ok' } : run)
    })
    lost()
    return seen
  }

  it('is given up after three minutes where it is an action, and never goes out later', async () => {
    const server = sleeper()
    const failed = failure(setOutAt('r1'))
    const settled = vi.fn()
    void failed.then(settled)
    await vi.advanceTimersByTimeAsync(3 * MINUTE - 1)
    expect(settled).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)
    expect(await failed).toBeInstanceOf(Unreachable)
    server.awake = true
    await vi.advanceTimersByTimeAsync(10 * MINUTE)
    expect(sinceHeard()).not.toBe(Infinity)
    expect([...server.asked]).toEqual(['/api/health'])
  })

  it('is given up by the clock, which goes on while a laptop sleeps and its timers do not', async () => {
    const server = sleeper()
    const failed = failure(setOutAt('r1'))
    await vi.advanceTimersByTimeAsync(1000)
    vi.setSystemTime(Date.now() + 180 * MINUTE)
    server.awake = true
    await vi.advanceTimersByTimeAsync(10_000)
    expect(await failed).toBeInstanceOf(Unreachable)
    expect([...server.asked]).toEqual(['/api/health'])
  })

  it('waits on where it only reads the run, unless it is told by when', async () => {
    const server = sleeper()
    const read = readRun('r1')
    const readBy = failure(readRun('r1', Date.now() + MINUTE))
    await vi.advanceTimersByTimeAsync(MINUTE)
    expect(await readBy).toBeInstanceOf(Unreachable)
    await vi.advanceTimersByTimeAsync(20 * MINUTE)
    server.awake = true
    await vi.advanceTimersByTimeAsync(10_000)
    expect(await read).toEqual(run)
  })

  it('still reads the run from a server awake where that time is over', async () => {
    answer(() => jsonAnswer(run))
    expect(await readRun('r1', Date.now() - 1)).toEqual(run)
  })
})

describe('reading a run', () => {
  it('answers the run', async () => {
    answer(() => jsonAnswer(run))
    expect(await readRun(run.id)).toEqual(run)
  })

  it('answers null for a run the app no longer has, or one the player left', async () => {
    answer(() => jsonAnswer({ detail: 'no such run' }, 404))
    expect(await readRun('r1')).toBeNull()
    answer(() => jsonAnswer({ ...run, phase: 'ended', next: null, end: { reason: 'left', at: 0 } }))
    expect(await readRun('r1')).toBeNull()
  })

  it('answers a run that came to its end', async () => {
    const ended = { ...run, phase: 'ended', next: null, end: { reason: 'arrived', at: 7 } }
    answer(() => jsonAnswer(ended))
    expect(await readRun('r1')).toEqual(ended)
  })

  it.each([409, 500])('throws a %i of the app’s, as the run may yet be read', async (status) => {
    answer(() => jsonAnswer({ detail: 'the run cannot be read' }, status))
    expect(await failure(readRun('r1'))).toBeInstanceOf(Refused)
  })

  it('throws a 404 of the host’s, which says nothing of the run', async () => {
    answer(() => htmlAnswer(404))
    expect(await failure(readRun('r1'))).toBeInstanceOf(Unreachable)
  })
})

describe('reading a crossing again', () => {
  it("refuses a missing crossing with the server's words", async () => {
    answer(() => jsonAnswer({ detail: 'no such crossing' }, 404))
    const error = await failure(getPast('r1', 3))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['no such crossing'])
  })

  it('cannot reach the server behind a page of the host’s', async () => {
    answer(() => htmlAnswer(500))
    expect(await failure(getPast('r1', 0))).toBeInstanceOf(Unreachable)
  })
})

describe('the words of a failure', () => {
  it('are the thrown value itself when it is no error', () => {
    expect(wordsOf('lost connection')).toEqual(['lost connection'])
  })
})

type Listener = (message: MessageEvent<string>) => void

/** A stand-in for the browser's EventSource: the test sends events and fails the connection. */
class FakeEventSource {
  static readonly CONNECTING = 0
  static readonly OPEN = 1
  static readonly CLOSED = 2
  static opened: FakeEventSource[] = []

  readonly url: string
  readyState = FakeEventSource.CONNECTING
  onerror: ((event: Event) => void) | null = null
  closes = 0
  private readonly listeners = new Map<string, Listener[]>()

  constructor(url: string) {
    this.url = url
    FakeEventSource.opened.push(this)
  }

  addEventListener(name: string, listener: Listener): void {
    this.listeners.set(name, [...(this.listeners.get(name) ?? []), listener])
  }

  close(): void {
    this.readyState = FakeEventSource.CLOSED
    this.closes += 1
  }

  /** The server sends its event number `id`. */
  send(id: number, name: string, data: unknown): void {
    for (const listener of this.listeners.get(name) ?? []) {
      listener(new MessageEvent(name, { data: JSON.stringify(data), lastEventId: String(id) }))
    }
  }

  /** The connection fails, and the browser leaves the source in `state`: CONNECTING while it
   * reconnects, CLOSED once it gives up (the server answered 204 or 404). */
  fail(state: number): void {
    this.readyState = state
    this.onerror?.(new Event('error'))
  }
}

function follow(runId = 'r1', seen = 0) {
  FakeEventSource.opened = []
  vi.stubGlobal('EventSource', FakeEventSource)
  const onEvent = vi.fn()
  const onGone = vi.fn()
  const stop = followTelling(runId, seen, onEvent, onGone)
  const [source] = FakeEventSource.opened
  return { source, onEvent, onGone, stop }
}

describe('following a telling', () => {
  it("follows the run's telling and passes each event on with its number while it lasts", () => {
    const { source, onEvent } = follow('r7')
    expect(source.url).toBe('/api/runs/r7/telling')
    source.send(1, 'beat', { step: 1, text: 'The dune sang.' })
    expect(onEvent).toHaveBeenCalledWith({ name: 'beat', data: { step: 1, text: 'The dune sang.' } }, 1)
    expect(source.closes).toBe(0)
  })

  it('passes over the events already seen, which a new source is sent again', () => {
    const { source, onEvent } = follow('r1', 2)
    source.send(1, 'step', { turn: 1 })
    source.send(2, 'beat', { turn: 1 })
    expect(onEvent).not.toHaveBeenCalled()
    source.send(3, 'beat', { turn: 1 })
    expect(onEvent).toHaveBeenCalledTimes(1)
    expect(onEvent).toHaveBeenCalledWith({ name: 'beat', data: { turn: 1 } }, 3)
  })

  it.each(['told', 'untold'])('closes the source on %s and never reports it gone', (name) => {
    const { source, onEvent, onGone } = follow()
    source.send(1, name, { run: null })
    expect(onEvent).toHaveBeenCalledWith({ name, data: { run: null } }, 1)
    expect(source.closes).toBe(1)
    source.fail(FakeEventSource.CLOSED)
    expect(onGone).not.toHaveBeenCalled()
  })

  it('reports the telling gone once when the browser gives up before a last event', () => {
    const { source, onGone } = follow()
    source.send(1, 'step', { step: 1 })
    source.fail(FakeEventSource.CLOSED)
    expect(onGone).toHaveBeenCalledTimes(1)
    expect(source.closes).toBe(1)
  })

  it('does nothing while the browser reconnects', () => {
    const { source, onEvent, onGone } = follow()
    source.fail(FakeEventSource.CONNECTING)
    expect(onGone).not.toHaveBeenCalled()
    expect(onEvent).not.toHaveBeenCalled()
    expect(source.closes).toBe(0)
  })

  it('closes the source when stopped, and reports nothing gone after', () => {
    const { source, onGone, stop } = follow()
    stop()
    expect(source.closes).toBe(1)
    source.fail(FakeEventSource.CLOSED)
    expect(onGone).not.toHaveBeenCalled()
  })
})
