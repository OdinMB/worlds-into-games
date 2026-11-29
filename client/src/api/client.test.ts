import { afterEach, describe, expect, it, vi } from 'vitest'

import { Refused, currentRun, followTelling, getPast, setOut, wordsOf } from './client'

afterEach(() => {
  vi.unstubAllGlobals()
})

/** Every request is answered with this status, body and status text. */
function answer(status: number, body: string, statusText = ''): void {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(body, { status, statusText })),
  )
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

const json = JSON.stringify
const setOutAt = (runId: string) => setOut(runId, { forward: [], rite: null, customs: [] })

describe('a request', () => {
  it('answers null for no open run', async () => {
    answer(200, 'null')
    expect(await currentRun()).toBeNull()
  })

  it('turns a 409 with problems into a refusal carrying each of them', async () => {
    answer(409, json({ problems: ['nobody steps forward', 'the rite is not known'] }))
    const error = await failure(setOutAt('r1'))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['nobody steps forward', 'the rite is not known'])
  })

  it("turns a 422 validation detail into a refusal with each entry's message", async () => {
    const detail = [
      { loc: ['body', 'forward', 0, 'member'], msg: 'String should match pattern', type: 'x' },
      'a bare entry',
    ]
    answer(422, json({ detail }))
    const error = await failure(setOutAt('r1'))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['String should match pattern', 'a bare entry'])
  })

  it('turns a 409 with a string detail into a refusal with that detail', async () => {
    answer(409, json({ detail: 'the threshold is being told' }))
    expect(wordsOf(await failure(setOutAt('r1')))).toEqual(['the threshold is being told'])
  })

  it('words a refusal whose body is not JSON by its status line', async () => {
    answer(409, 'busy', 'Conflict')
    const error = await failure(setOutAt('r1'))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['409 Conflict'])
  })

  it('fails any other status with a plain error naming the route and status', async () => {
    answer(500, 'Internal Server Error', 'Internal Server Error')
    const error = await failure(setOutAt('r1'))
    expect(error).not.toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['/api/runs/r1/set-out: 500 Internal Server Error'])
  })
})

describe('reading a crossing again', () => {
  it("refuses a missing crossing with the server's words", async () => {
    answer(404, json({ detail: 'no such crossing' }), 'Not Found')
    const error = await failure(getPast('r1', 3))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['no such crossing'])
  })

  it('refuses a server error too, by its status line', async () => {
    answer(500, '<html>oops</html>', 'Internal Server Error')
    const error = await failure(getPast('r1', 0))
    expect(error).toBeInstanceOf(Refused)
    expect(wordsOf(error)).toEqual(['500 Internal Server Error'])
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

  /** The server sends an event. */
  send(name: string, data: unknown): void {
    for (const listener of this.listeners.get(name) ?? []) {
      listener(new MessageEvent(name, { data: JSON.stringify(data) }))
    }
  }

  /** The connection fails, and the browser leaves the source in `state`: CONNECTING while it
   * reconnects, CLOSED once it gives up (the server answered 204 or 404). */
  fail(state: number): void {
    this.readyState = state
    this.onerror?.(new Event('error'))
  }
}

function follow(runId = 'r1') {
  FakeEventSource.opened = []
  vi.stubGlobal('EventSource', FakeEventSource)
  const onEvent = vi.fn()
  const onGone = vi.fn()
  const stop = followTelling(runId, onEvent, onGone)
  const [source] = FakeEventSource.opened
  return { source, onEvent, onGone, stop }
}

describe('following a telling', () => {
  it("follows the run's telling and passes each event on while it lasts", () => {
    const { source, onEvent } = follow('r7')
    expect(source.url).toBe('/api/runs/r7/telling')
    source.send('beat', { step: 1, text: 'The dune sang.' })
    expect(onEvent).toHaveBeenCalledWith({ name: 'beat', data: { step: 1, text: 'The dune sang.' } })
    expect(source.closes).toBe(0)
  })

  it.each(['told', 'untold'])('closes the source on %s and never reports it gone', (name) => {
    const { source, onEvent, onGone } = follow()
    source.send(name, { run: null })
    expect(onEvent).toHaveBeenCalledWith({ name, data: { run: null } })
    expect(source.closes).toBe(1)
    source.fail(FakeEventSource.CLOSED)
    expect(onGone).not.toHaveBeenCalled()
  })

  it('reports the telling gone once when the browser gives up before a last event', () => {
    const { source, onGone } = follow()
    source.send('step', { step: 1 })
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
