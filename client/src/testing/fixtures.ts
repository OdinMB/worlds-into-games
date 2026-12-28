// Small run views and catalogue entries for the client's unit tests: synthetic, never a real
// player's run.

import type {
  Ahead,
  CrewMember,
  HistoryEntry,
  Member,
  Rest,
  RestAction,
  RestEffect,
  RestKind,
  RestLine,
  RestLineOf,
  RunView,
  StepEndEvent,
  TellingEvent,
  ThresholdView,
} from '../api/types'
import { initialPlayback, playback, type Playback } from '../episode/playback'

/** A crew member as the catalogue lists them, with a name and nothing else of note. */
export function crewEntry(id: string, name: string): CrewMember {
  return { id, name, old_trade: '', history: '', picture: '', traits: [], starting_item: 'palm-rope' }
}

export function member(
  id: string,
  item: string | null = null,
  status: Member['status'] = 'fresh',
): Member {
  const wounds =
    status === 'wounded' ? [{ id: `${id}-wound`, name: `${id}'s wound`, cost: '' }] : []
  return { member: id, status, item, wounds, scars: [], lost_at: status === 'lost' ? 0 : null }
}

export function threshold(name = 'The Well of Seven Ropes'): ThresholdView {
  return {
    index: 0,
    challenge: { id: 'c', name, kind: 'place', picture: 'p', opening: '', signs: [], stakes: '', wait_passage: '' },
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

/** A threshold after the next that recon reached, with nothing turned up yet. */
export function ahead(index: number): Ahead {
  return {
    index,
    challenge: `c${index}`,
    name: `Threshold ${index}`,
    picture: `challenge.c${index}.main`,
    face_up: [],
    clues: [],
  }
}

export function restAction(id: string, cost: number, effect: RestEffect, taken = false): RestAction {
  return { id, name: id, description: '', cost, taken, effect }
}

/** A resting place with one action of each kind (two tends), none taken yet; `change` adjusts
 * the visit. */
export function restingPlace(change: Partial<Rest> = {}): Rest {
  return {
    place: 'salt-market',
    name: 'The Salt Market',
    picture: 'place.salt-market',
    description: '',
    actions: [
      restAction('barter', 1, { kind: 'trade', gains: ['palm-rope'] }),
      restAction('ask-carters', 0, { kind: 'recon', reveals: 'clue', ahead: 2 }),
      restAction('healer', 1, { kind: 'tend', scope: 'one' }),
      restAction('bathhouse', 0, { kind: 'tend', scope: 'all' }),
      restAction('elder', 0, { kind: 'learn', teaches: ['salt-ring', 'no-true-names'] }),
    ],
    actions_left: 3,
    closed: false,
    ...change,
  }
}

/** The action of `rest` with this id. */
export function actionOf(rest: Rest, id: string): RestAction {
  const found = rest.actions.find((action) => action.id === id)
  if (found === undefined) throw new Error(`no action ${id}`)
  return found
}

/** An action taken at a resting place, as History has it, with nothing gained yet. */
export function restLine<K extends RestKind>(kind: K, change: Partial<RestLineOf<K>> = {}): RestLineOf<K> {
  const said = { action: `${kind}-action`, name: `A ${kind}`, paid: null }
  const empty: { [Kind in RestKind]: RestLineOf<Kind> } = {
    trade: { ...said, kind: 'trade', gained: [] },
    recon: { ...said, kind: 'recon', face_up: [], clues: [] },
    tend: { ...said, kind: 'tend', tended: [] },
    learn: { ...said, kind: 'learn', learned: null },
  }
  const line: RestLineOf<K> = empty[kind]
  return { ...line, ...change }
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
    rest: null,
  }
}

/** A crossed threshold whose visit to the resting place before it took `taken`. */
export function visited(index: number, taken: RestLine[]): HistoryEntry {
  return { ...entry(index), rest: { place: 'salt-market', name: 'The Salt Market', taken } }
}

/** A run on the road before its first threshold, walked by `crew`; `change` adjusts the rest. */
export function runView(crew: Member[], change: Partial<RunView> = {}): RunView {
  return {
    id: '0'.repeat(32),
    phase: 'road',
    position: 0,
    road_length: 8,
    rests: [
      { index: 3, name: null },
      { index: 6, name: null },
    ],
    crew,
    spares: [],
    rites: [],
    customs: [],
    next: threshold(),
    rest: null,
    ahead: [],
    history: [],
    end: null,
    ...change,
  }
}

/** A run standing at an open resting place before threshold 3, walked by `crew`; `change`
 * adjusts the rest. The place is named on the road, being reached. */
export function atRest(crew: Member[], change: Partial<RunView> = {}): RunView {
  return runView(crew, {
    position: 3,
    rests: [
      { index: 3, name: 'The Salt Market' },
      { index: 6, name: null },
    ],
    rest: restingPlace(),
    history: [entry(0), entry(1), entry(2)],
    ...change,
  })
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
