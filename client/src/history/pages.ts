// The History's spreads: one crossed threshold per page, two per spread, newest first; how many
// there are, and which holds a crossing, for the routes and the re-readings' way back.

import type { HistoryEntry } from '../api/types'

export interface HistorySpreadPages {
  left: HistoryEntry
  right: HistoryEntry | null
}

/** The spreads newest first: `#history` (page 1) holds the newest two crossings. */
export function historyPages(history: HistoryEntry[]): HistorySpreadPages[] {
  const newest = [...history].reverse()
  const spreads: HistorySpreadPages[] = []
  for (let i = 0; i < newest.length; i += 2) {
    spreads.push({ left: newest[i], right: newest[i + 1] ?? null })
  }
  return spreads
}

/** How many History spreads the book has: two crossings to a spread, and one placard spread
 * before any crossing. */
export function historySpreadCount(historyLength: number): number {
  return Math.max(1, Math.ceil(historyLength / 2))
}

/** The History spread (its page, 1 the newest) that holds `crossing`, counted from 1 in road
 * order, of `historyLength` crossings. */
export function historyPageOf(crossing: number, historyLength: number): number {
  return Math.floor((historyLength - crossing) / 2) + 1
}
