// What the book shows and what the player can do in it: the run on show with the telling, the
// loadout and the words around it, which api/useRun.ts holds and every spread reads. The run the
// book shows is open (on the road before a threshold, at a resting place or not, or telling) or
// ended, never one passed off as the other.

import type {
  Catalogue,
  NewRunRequest,
  RestActionRequest,
  RunEnd,
  RunView,
  SetOutRequest,
  ThresholdView,
} from '../api/types'
import type { LoadoutForm } from '../challenge/loadout'
import type { Playback } from '../episode/playback'

/** Everything the book shows, the same object until something in it changes. */
export interface RunData {
  catalogue: Catalogue
  /** The run on show, or null before one begins. */
  run: RunView | null
  /** What the book shows of the telling under way. */
  playback: Playback
  /** The loadout set for the threshold ahead. */
  form: LoadoutForm
  /** An action is with the server. */
  busy: boolean
  /** Why the last action was not taken, until the next action or turn, or that an action waits on
   * a server asleep. */
  problems: string[]
}

/** A run still on the road: before its next threshold (at a resting place or not), or telling
 * it. */
export type OpenRun = RunView & { phase: 'road' | 'telling'; next: ThresholdView }

/** A run whose road is over. */
export type EndedRun = RunView & { phase: 'ended'; end: RunEnd }

export function isOpen(run: RunView): run is OpenRun {
  return run.phase !== 'ended' && run.next !== null
}

export function isEnded(run: RunView): run is EndedRun {
  return run.phase === 'ended' && run.end !== null
}

/** What the book shows: an open run or an ended one. */
export interface BookData extends RunData {
  run: OpenRun | EndedRun
}

/** The book open on a run still on the road, as its Resting place, Challenge, crew, Items,
 * Rites & Customs and live episode spreads read it. */
export type OpenBook = BookData & { run: OpenRun }

/** The book open on a run whose road is over. */
export type EndedBook = BookData & { run: EndedRun }

export function isBook(data: RunData): data is BookData {
  return data.run !== null && (isOpen(data.run) || isEnded(data.run))
}

/** Each resolves to whether the server took it. */
export interface BookActions {
  /** Takes an action at the resting place the crew stand at. */
  rest: (request: RestActionRequest) => Promise<boolean>
  exchange: (member: string, item: string | null) => Promise<boolean>
  setOut: (request: SetOutRequest) => Promise<boolean>
  changeLoadout: (form: LoadoutForm) => void
  /** After a telling, told or untold: the run before its next threshold. */
  goOn: () => void
  begin: (request: NewRunRequest) => Promise<boolean>
  /** After the run's end: the crew pick again. */
  beginAgain: () => void
  /** Ends the open run on the server, then shows the crew pick; refused while a threshold is
   * told. */
  beginAnew: () => Promise<boolean>
}
