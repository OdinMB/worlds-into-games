// The History's spreads: one crossed threshold per page, two per spread, newest first.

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
