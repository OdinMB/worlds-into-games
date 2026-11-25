// The API's shapes, mirrored by hand from server/src/narrative_rogue/api/views.py and the
// request models in api/runs.py and run/state.py. Pieces travel by id; the catalogue names them.

export interface Trait {
  id: string
  name: string
  gift: string
  cost: string
}

export interface CrewMember {
  id: string
  name: string
  old_trade: string
  history: string
  picture: string
  traits: Trait[]
}

/** An item, stance, rite or custom; stances have no picture. */
export interface Piece {
  id: string
  name: string
  description: string
  picture: string | null
}

export interface Catalogue {
  crew: CrewMember[]
  items: Piece[]
  stances: Piece[]
  rites: Piece[]
  customs: Piece[]
}

export interface Wound {
  id: string
  name: string
  cost: string
}

export type Status = 'lost' | 'wounded' | 'weary' | 'fresh'

export interface Member {
  member: string
  status: Status
  item: string | null
  wounds: Wound[]
  scars: Trait[]
  lost_at: number | null
}

export interface Challenge {
  id: string
  name: string
  kind: string
  picture: string
  opening: string
  signs: string[]
  stakes: string
}

export interface Condition {
  id: string
  name: string
  description: string
}

export interface ThresholdView {
  index: number
  challenge: Challenge
  conditions: Condition[]
  rumours: string[]
}

export interface Consequence {
  name: string
  kind: 'gained' | 'lost'
  grave: boolean
  target: string | null
}

export interface HistoryEntry {
  index: number
  challenge: string
  name: string
  picture: string | null
  gained: string[]
  lost: string[]
  spent: string[]
  stayed_behind: string[]
}

export type Phase = 'night' | 'telling' | 'ended'

export interface RunEnd {
  reason: 'arrived' | 'too-few-walk'
  at: number
}

export interface RunView {
  id: string
  phase: Phase
  position: number
  road_length: number
  crew: Member[]
  spares: string[]
  next: ThresholdView | null
  history: HistoryEntry[]
  end: RunEnd | null
}

/** Starting a run: the five picked, or drawn at random. */
export type NewRunRequest = { crew: string[] } | { randomize: true }

export interface ForwardChoice {
  member: string
  stance: string
  carries_item: boolean
}

export interface SetOutRequest {
  forward: ForwardChoice[]
  rite: string | null
  customs: string[]
}

// --- a telling's events ---

export interface StepEvent {
  turn: number
  title: string
}

export interface BeatEvent {
  turn: number
  actor: string
  action: string
  target: string | null
  item: string | null
  lights: string[]
  line: string
  pictures: string[]
  close_up: string | null
}

export interface StepEndEvent {
  turn: number
  consequence: Consequence | null
}

export interface RevealPart {
  slot: 'asks' | 'forbids' | 'third'
  label: string
  facts: string
}

export interface Reveal {
  parts: RevealPart[]
  hook: { line: string; subject: string | null } | null
  deciding: string[]
}

export interface ToldEvent {
  epilogue: string
  picture: string
  debrief: { member: string; line: string }[]
  reveal: Reveal
  run: RunView
}

export interface UntoldEvent {
  failure: string
  run: RunView
}

/** Every event of a telling, by its server-sent event name. */
export type TellingEvent =
  | { name: 'step'; data: StepEvent }
  | { name: 'beat'; data: BeatEvent }
  | { name: 'step-end'; data: StepEndEvent }
  | { name: 'retold'; data: Record<string, never> }
  | { name: 'told'; data: ToldEvent }
  | { name: 'untold'; data: UntoldEvent }

export const TELLING_EVENT_NAMES: readonly TellingEvent['name'][] = [
  'step',
  'beat',
  'step-end',
  'retold',
  'told',
  'untold',
]
