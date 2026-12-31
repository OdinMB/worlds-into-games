// The API's shapes, mirrored by hand from server/src/worlds_into_games/api/views/, rest_views.py and
// the request models in api/runs.py and run/state.py. Pieces travel by id; the catalogue names them.

export interface Trait {
  id: string
  name: string
  gift: string
  cost: string
}

/** A member of the roster, with the item they bring to a run (ADR-0037). */
export interface CrewMember {
  id: string
  name: string
  old_trade: string
  history: string
  picture: string
  traits: Trait[]
  starting_item: string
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

export type Status = 'lost' | 'wounded' | 'fresh'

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
  /** A short passage for the wait before the first beat, telling only what the core shows. */
  wait_passage: string
}

export interface Condition {
  id: string
  name: string
  description: string
}

export type SlotName = 'asks' | 'forbids' | 'third'

/** A part of the threshold ahead turned face-up: its label and its facts. */
export interface FaceUp {
  slot: SlotName
  label: string
  facts: string
}

/** A part of the threshold ahead still face-down: only its label. */
export interface Part {
  slot: SlotName
  label: string
}

/** A clue recon heard: its wording and the name of the resting place it was heard at; never
 * which part it speaks to. */
export interface HeardClue {
  wording: string
  place: string
}

export interface ThresholdView {
  index: number
  challenge: Challenge
  conditions: Condition[]
  rumours: string[]
  face_up: FaceUp[]
  face_down: Part[]
  clues: HeardClue[]
}

/** A threshold after the next that recon reached (ADR-0031): its challenge's id, name and
 * picture, and what recon turned up there; nothing more of it. */
export interface Ahead {
  index: number
  challenge: string
  name: string
  picture: string
  face_up: FaceUp[]
  clues: HeardClue[]
}

// --- a resting place ---

/** What a resting place's action does, by kind: the items a trade gains, how far a recon looks
 * and what it turns up, whether a tend closes one wound or every walker's, the rites or customs a
 * learn teaches (one is learned). */
export type RestEffect =
  | { kind: 'trade'; gains: string[] }
  | { kind: 'recon'; reveals: 'part' | 'clue'; ahead: number }
  | { kind: 'tend'; scope: 'one' | 'all' }
  | { kind: 'learn'; teaches: string[] }

export type RestKind = RestEffect['kind']

/** One action of the resting place the crew stand at: its price in items (0 or 1), whether it
 * is taken this visit, and its effect. */
export interface RestAction {
  id: string
  name: string
  description: string
  cost: number
  taken: boolean
  effect: RestEffect
}

/** The resting place the crew stand at before the threshold ahead, and its visit: how many more
 * actions it allows, and whether it is closed (the crew set out from it and the threshold was
 * left untold). */
export interface Rest {
  place: string
  name: string
  /** `place.<id>`. */
  picture: string
  description: string
  actions: RestAction[]
  actions_left: number
  closed: boolean
}

/** A resting place on the road: the threshold it stands before, and its name once the crew have
 * reached it; null for one ahead. */
export interface RestMark {
  index: number
  name: string | null
}

/** A wound a tend closed into its scar: the member, and the wound card's name. */
export interface Tended {
  member: string
  wound: string
}

/** A part a recon turned face-up: the threshold's index and challenge name, and the part. */
export interface RevealedPart {
  index: number
  name: string
  slot: SlotName
  label: string
  facts: string
}

/** A clue a recon heard: the threshold's index and challenge name, and its wording. */
export interface RevealedClue {
  index: number
  name: string
  wording: string
}

interface RestLineBase {
  action: string
  name: string
  paid: string | null
}

/** One action taken at a resting place, as History says it, by its kind: the item paid, and what
 * it gave, the items a trade gained, the parts a recon turned face-up and the clues it heard, the
 * wounds a tend closed, the rite or custom a learn taught. */
export type RestLine =
  | (RestLineBase & { kind: 'trade'; gained: string[] })
  | (RestLineBase & { kind: 'recon'; face_up: RevealedPart[]; clues: RevealedClue[] })
  | (RestLineBase & { kind: 'tend'; tended: Tended[] })
  | (RestLineBase & { kind: 'learn'; learned: string | null })

/** The History line of one kind of action. */
export type RestLineOf<K extends RestKind> = Extract<RestLine, { kind: K }>

/** The visit to the resting place before a crossed threshold, each action taken in order. */
export interface RestVisit {
  place: string
  name: string
  taken: RestLine[]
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
  /** The visit to the resting place before this threshold, where one stood. */
  rest: RestVisit | null
}

export type Phase = 'road' | 'telling' | 'ended'

/** How the run ended: the road walked (`arrived`) or too few walking (`too-few-walk`), at the
 * threshold crossed last; or the player left it for a new run (`left`), at the one ahead. */
export interface RunEnd {
  reason: 'arrived' | 'too-few-walk' | 'left'
  at: number
}

export interface RunView {
  id: string
  phase: Phase
  position: number
  road_length: number
  /** The resting places on the road, by the threshold each stands before. */
  rests: RestMark[]
  crew: Member[]
  spares: string[]
  /** The rite ids the crew know. */
  rites: string[]
  /** The custom ids the crew know. */
  customs: string[]
  next: ThresholdView | null
  /** The resting place the crew stand at; null away from one and once the run has ended. */
  rest: Rest | null
  /** The thresholds after the next that recon reached, in road order; none once ended. */
  ahead: Ahead[]
  history: HistoryEntry[]
  end: RunEnd | null
}

/** Starting a run: the five picked, or drawn at random. */
export type NewRunRequest = { crew: string[] } | { randomize: true }

export interface ForwardChoice {
  member: string
  /** Null: no particular one. */
  stance: string | null
  carries_item: boolean
}

export interface SetOutRequest {
  forward: ForwardChoice[]
  rite: string | null
  customs: string[]
}

/** An action taken at the resting place: the item that pays it (null when free) and, for an
 * item a walker carries rather than a spare, that walker (the payer; null: a spare pays,
 * ADR-0038); a tend of one's patient and their wound, a learn's rite or custom. The kind comes
 * from the action id. */
export interface RestActionRequest {
  action: string
  paid?: string | null
  payer?: string | null
  patient?: string | null
  wound?: string | null
  learned?: string | null
}

/** The item the member is to hold, or null to put theirs down. */
export interface ExchangeRequest {
  member: string
  item: string | null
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

/** What follows a crossed threshold's steps: its epilogue and picture, and what the crew said.
 * What the threshold hid stays on the server. */
export interface Aftermath {
  epilogue: string
  picture: string
  debrief: { member: string; line: string }[]
}

/** The aftermath of the threshold just told, with the run after it. */
export type ToldEvent = Aftermath & { run: RunView }

/** Why a telling came to nothing (`UntoldKind` in run/untold.py). */
export type UntoldKind =
  | 'refusal'
  | 'invalid'
  | 'truncated'
  | 'rejected'
  | 'timeout'
  | 'transport'
  | 'moved-outcome'
  | 'error'

export interface UntoldEvent {
  /** `lost` is the client's own word, never the server's: a restart took the telling (useTelling.ts). */
  failure: UntoldKind | 'lost'
  run: RunView
}

/** A shown part of an episode: a step opening, a beat, a step ending. */
export type PastPart =
  | { name: 'step'; data: StepEvent }
  | { name: 'beat'; data: BeatEvent }
  | { name: 'step-end'; data: StepEndEvent }

/** Every event of a telling, by its server-sent event name. */
export type TellingEvent =
  | PastPart
  | { name: 'retold'; data: Record<string, never> }
  | { name: 'told'; data: ToldEvent }
  | { name: 'untold'; data: UntoldEvent }

/** A crossed threshold read again (`GET /api/runs/{id}/history/{index}`): its challenge, its
 * episode's parts as they were streamed, and its aftermath. */
export interface PastView {
  challenge: Challenge
  parts: PastPart[]
  told: Aftermath
}

export const TELLING_EVENT_NAMES: readonly TellingEvent['name'][] = [
  'step',
  'beat',
  'step-end',
  'retold',
  'told',
  'untold',
]
