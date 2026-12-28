// When an open run keeps the server up: while someone is at the page. Reading an episode, or
// thinking over a loadout, sends no request, and the server would fall asleep behind it; a page
// left open in a hidden tab, or untouched for long, lets it.

import { ping, sinceHeard } from './awake'

const CHECK_MS = 60_000
/** An answer older than this is worth a ping, well before the server falls asleep. */
const STALE_MS = 10 * 60_000
/** A page untouched for this long is taken for left. */
const LEFT_MS = 30 * 60_000

/** Keeps the server up until the returned function is called. Coming back to the page, or touching
 * it, starts waking a server that has gone to sleep since. */
export function keepAwake(): () => void {
  let touched = Date.now()

  function check(): void {
    if (document.visibilityState !== 'visible') return
    if (Date.now() - touched >= LEFT_MS) return
    if (sinceHeard() > STALE_MS) void ping()
  }

  function touch(): void {
    touched = Date.now()
    check()
  }

  function turned(): void {
    if (document.visibilityState === 'visible') touch()
  }

  const timer = setInterval(check, CHECK_MS)
  document.addEventListener('visibilitychange', turned)
  window.addEventListener('pointerdown', touch)
  window.addEventListener('keydown', touch)
  return () => {
    clearInterval(timer)
    document.removeEventListener('visibilitychange', turned)
    window.removeEventListener('pointerdown', touch)
    window.removeEventListener('keydown', touch)
  }
}
