// Small run views for the client's unit tests: synthetic, never a real player's run.

import type {
  HistoryEntry,
  Member,
  Night,
  RunView,
  StepEndEvent,
  TellingEvent,
  ThresholdView,
} from '../api/types'
import { initialPlayback, playback, type Playback } from '../episode/playback'

export function member(
  id: string,
  item: string | null = null,
  status: Member['status'] = 'fresh',
): Member {
  const wounds =
    status === 'wounded' ? [{ id: `${id}-wound`, name: `${id}'s wound`, cost: '' }] : []
  return { member: id, status, item, wounds, scars: [], lost_at: status === 'lost' ? 0 : null }
}

export const tonight: Night = {
  settlement: false,
  slots: 2,
  jobs_left: 2,
  job_change: 0,
  waivers_left: 0,
  asked: null,
  jobs: [],
  closed: false,
}

export function threshold(name = 'The Well of Seven Ropes'): ThresholdView {
  return {
    index: 0,
    challenge: { id: 'c', name, kind: 'place', picture: 'p', opening: '', signs: [], stakes: '' },
    conditions: [],
    rumours: [],
    face_up: [],
    face_down: [
      { slot: 'asks', label: 'What it asks' },
      { slot: 'forbids', label: 'What it forbids' },
      { slot: 'third', label: 'The third' },
    ],
    clues: [],
  }
}

export function entry(index: number): HistoryEntry {
  return {
    index,
    challenge: `c${index}`,
    name: `Threshold ${index}`,
    picture: null,
    gained: [],
    lost: [],
    spent: [],
    stayed_behind: [],
    jobs: [],
    clues: [],
  }
}

/** A run at its night before the first threshold, walked by `crew`; `change` adjusts the rest. */
export function runView(crew: Member[], change: Partial<RunView> = {}): RunView {
  return {
    id: 'r',
    phase: 'night',
    position: 0,
    road_length: 8,
    settlements: [3, 6],
    crew,
    spares: [],
    next: threshold(),
    night: tonight,
    history: [],
    end: null,
    ...change,
  }
}

/** A telling's playback after these events. */
export function played(events: TellingEvent[]): Playback {
  return events.reduce(playback, initialPlayback)
}

export function step(turn: number): TellingEvent {
  return { name: 'step', data: { turn, title: `Step ${turn}` } }
}

export function stepEnd(turn: number, consequence: StepEndEvent['consequence'] = null): TellingEvent {
  return { name: 'step-end', data: { turn, consequence } }
}
