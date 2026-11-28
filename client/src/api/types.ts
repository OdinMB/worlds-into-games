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

/** A clue as a member told it; never which part it speaks to. */
export interface HeardClue {
  wording: string
  member: string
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

export type JobKind = 'scout' | 'tend'

/** A job worked at the night: a Scout's part, or a Tend's patient and the item it cost. */
export interface Job {
  kind: JobKind
  member: string
  part: SlotName | null
  patient: string | null
  item: string | null
}

export interface Night {
  settlement: boolean
  slots: number
  jobs_left: number
  /** Always 0 since no consequence lands on the night (ADR-0029); goes with the night. */
  job_change: number
  /** Always 0, as `job_change`. */
  waivers_left: number
  asked: string | null
  jobs: Job[]
  /** The crew set out from this night and the threshold was left untold: no more jobs or asks. */
  closed: boolean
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
  jobs: Job[]
  clues: HeardClue[]
}

export type Phase = 'night' | 'telling' | 'ended'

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
  /** The positions on the road whose camp, the night before that threshold, is a settlement. */
  settlements: number[]
  crew: Member[]
  spares: string[]
  next: ThresholdView | null
  night: Night | null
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

/** A job given at the night: a Scout of a face-down part, or a Tend of a patient's wound paid
 * with a spare (null only while a waiver is left, which no consequence grants since ADR-0029). */
export type JobRequest =
  | { kind: 'scout'; member: string; part: SlotName }
  | { kind: 'tend'; member: string; patient: string; wound: string; item: string | null }

export interface AskRequest {
  member: string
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

export interface RevealPart {
  slot: SlotName
  label: string
  facts: string
}

export interface Reveal {
  parts: RevealPart[]
  hook: { line: string; subject: string | null } | null
  deciding: string[]
}

/** What follows a crossed threshold's steps: its epilogue and picture, what the crew said, and
 * what it turned face-up. */
export interface Aftermath {
  epilogue: string
  picture: string
  debrief: { member: string; line: string }[]
  reveal: Reveal
}

/** The aftermath of the threshold just told, with the run after it. */
export type ToldEvent = Aftermath & { run: RunView }

export interface UntoldEvent {
  failure: string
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
