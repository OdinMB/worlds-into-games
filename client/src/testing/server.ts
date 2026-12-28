// What the client may hear when it asks the server something, for the unit tests that stand in for
// `fetch`: the app's own JSON, a host's HTML page, and no answer at all.

import { vi } from 'vitest'

/** The app's own answer: `body` as JSON. */
export function jsonAnswer(body: unknown, status = 200, statusText = ''): Response {
  return new Response(JSON.stringify(body), {
    status,
    statusText,
    headers: { 'Content-Type': 'application/json' },
  })
}

/** A page the host answers with in the app's place. */
export function htmlAnswer(status = 200): Response {
  return new Response('<html>one moment</html>', { status, headers: { 'Content-Type': 'text/html' } })
}

/** A request nobody answers: it fails only once its own signal gives it up. */
export function noAnswer(init?: RequestInit): Promise<Response> {
  return new Promise((_, reject) => {
    init?.signal?.addEventListener('abort', () => reject(new DOMException('', 'TimeoutError')))
  })
}

/** Has `AbortSignal.timeout` run on the test's fake timers, which do not reach it by themselves. */
export function fakeTimeouts(): void {
  vi.spyOn(AbortSignal, 'timeout').mockImplementation((ms) => {
    const controller = new AbortController()
    setTimeout(() => controller.abort(), ms)
    return controller.signal
  })
}
