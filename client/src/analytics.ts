// Counts visits to the overview and to the site's games with Simple Analytics, which sets no cookies. What its
// script sends is on the privacy page (../privacy/index.html): read the script again before saying
// anything else there. It leaves out what follows a `#`, and counts no change of it, so leafing
// through the book counts nothing; no address of ours holds a run's id. A browser that asks not to be
// tracked (`doNotTrack`) is not counted: the script sees to that itself.

const SCRIPT = 'https://scripts.simpleanalyticscdn.com/latest.js'

/** Whether visits at `hostname` count: only a production build's on a real site. The script itself
 * sends from anywhere, a build looked at on this machine or by its IP address included. */
export function counts(production: boolean, hostname: string): boolean {
  const named = hostname.includes('.') && !hostname.endsWith('.localhost') && !/^[\d.]+$/.test(hostname)
  return production && named
}

/** Counts this visit, on the owner's site only. A script that is blocked or does not come changes nothing
 * on the page. */
export function countVisit(): void {
  if (!import.meta.env.WITH_SITE || !counts(import.meta.env.PROD, location.hostname)) return
  const script = document.createElement('script')
  script.src = SCRIPT
  script.async = true
  document.head.append(script)
}
