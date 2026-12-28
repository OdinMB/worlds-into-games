// Getting the browser's run back from the server: on opening the book, and when the stream of a
// telling closes before its end. Every try first waits for the server to be awake (client.ts), so
// a slow waking is no failure; a server that is up and still gives no answer is, after three.

import { readRun, Unreachable } from './client'
import { pause } from './pause'
import type { RunView } from './types'

const TRIES = 3
const BETWEEN_MS = 3000

/** The run as the server holds it, or null where it is over for this browser. Throws what the last
 * try did; a refusal of the app's is final at once, since asking again would not change it. */
export async function reopen(id: string): Promise<RunView | null> {
  for (let tries = 1; ; tries++) {
    try {
      return await readRun(id)
    } catch (error) {
      if (!(error instanceof Unreachable) || tries === TRIES) throw error
    }
    await pause(BETWEEN_MS)
  }
}
