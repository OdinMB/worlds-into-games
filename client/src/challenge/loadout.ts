// The loadout form's rules, so the book offers only what the server will take: three slots for
// walking members, each member in one slot at most and with a stance or none, the one item a member
// holds carried or left, an item id at most once per threshold, one rite or none and one custom or
// none, of those the crew know. The server stays the authority (run/threshold.py and the
// arbiter's own check).

import type { Catalogue, Member, Piece, RunView, SetOutRequest } from '../api/types'
import { exchangeOptions, walking, type ExchangeOption } from '../items/holding'
import { knownPieces } from '../rites/shelf'

// The most a loadout takes, as the server has it.
export const MAX_FORWARD = 3
export const MAX_CUSTOMS = 1

export interface ForwardSlot {
  member: string
  /** Null: no particular one, which sets out as well as any. */
  stance: string | null
  carriesItem: boolean
}

export interface LoadoutForm {
  /** `MAX_FORWARD` slots, in the card order on the page; null is an empty slot. */
  forward: (ForwardSlot | null)[]
  rite: string | null
  /** The one custom `MAX_CUSTOMS` allows. */
  custom: string | null
}

export const emptyLoadout: LoadoutForm = {
  forward: Array.from({ length: MAX_FORWARD }, () => null),
  rite: null,
  custom: null,
}

/** A slot's picker: each walking member, then no one. */
export interface SlotChoice {
  member: string | null
  chosen: boolean
  /** Sits in another slot: choosing them here swaps the two. */
  elsewhere: boolean
}

/** An item chip's picker: carry it or leave it at camp, then the exchanges. */
export type ItemChoice =
  | { kind: 'carry'; chosen: boolean; allowed: boolean }
  | { kind: 'leave'; chosen: boolean }
  | ExchangeOption

function filled(form: LoadoutForm): ForwardSlot[] {
  return form.forward.filter((slot): slot is ForwardSlot => slot !== null)
}

function held(crew: Member[], member: string): string | null {
  return crew.find((m) => m.member === member)?.item ?? null
}

function walks(crew: Member[], member: string): boolean {
  const found = crew.find((m) => m.member === member)
  return found !== undefined && found.status !== 'lost'
}

/** Whether `member` could carry their item beside the other slots: they hold one, and no other
 * member in a slot carries an item of the same id. */
function free(form: LoadoutForm, crew: Member[], member: string): boolean {
  const item = held(crew, member)
  if (item === null) return false
  return !filled(form).some(
    (slot) => slot.member !== member && slot.carriesItem && held(crew, slot.member) === item,
  )
}

/** The stance a member placed on empty card `index` starts with: on the first card the world's first
 * stance (its going in first, `stances.yaml`), on the others none. */
export function startingStance(catalogue: Catalogue, index: number): string | null {
  return index === 0 ? (catalogue.stances[0]?.id ?? null) : null
}

/**
 * The form with `member` in slot `index`, or the slot emptied for null. A member already in
 * another slot swaps places with whoever is here, each keeping their stance and item; a member
 * newly placed keeps the slot's stance, or takes `starting` in an empty slot (`startingStance`),
 * and carries their item if no one else carries it. A member who stayed behind is refused.
 */
export function setSlot(
  form: LoadoutForm,
  crew: Member[],
  index: number,
  member: string | null,
  starting: string | null = null,
): LoadoutForm {
  const forward = [...form.forward]
  if (member === null) {
    forward[index] = null
    return { ...form, forward }
  }
  if (!walks(crew, member)) return form
  const there = forward.findIndex((slot) => slot?.member === member)
  if (there === index) return form
  if (there >= 0) {
    ;[forward[index], forward[there]] = [forward[there], forward[index]]
    return { ...form, forward }
  }
  const here = forward[index]
  const stance = here === null ? starting : here.stance
  forward[index] = null
  const carriesItem = free({ ...form, forward }, crew, member)
  forward[index] = { member, stance, carriesItem }
  return { ...form, forward }
}

function withSlot(form: LoadoutForm, member: string, change: (slot: ForwardSlot) => ForwardSlot) {
  return {
    ...form,
    forward: form.forward.map((slot) => (slot?.member === member ? change(slot) : slot)),
  }
}

/** The form with `member` in `stance`, or in no particular one for null. */
export function setStance(form: LoadoutForm, member: string, stance: string | null): LoadoutForm {
  return withSlot(form, member, (slot) => ({ ...slot, stance }))
}

/** Whether a member in a slot may carry their item: they hold one, and no other member in a
 * slot carries an item of the same id. */
export function canCarry(form: LoadoutForm, crew: Member[], member: string): boolean {
  if (!filled(form).some((slot) => slot.member === member)) return false
  return free(form, crew, member)
}

export function toggleCarry(form: LoadoutForm, crew: Member[], member: string): LoadoutForm {
  const slot = filled(form).find((s) => s.member === member)
  if (slot === undefined) return form
  if (slot.carriesItem) return withSlot(form, member, (s) => ({ ...s, carriesItem: false }))
  if (!canCarry(form, crew, member)) return form
  return withSlot(form, member, (s) => ({ ...s, carriesItem: true }))
}

export function setRite(form: LoadoutForm, rite: string | null): LoadoutForm {
  return { ...form, rite }
}

/** The form with `custom` sworn, or none for null. */
export function setCustom(form: LoadoutForm, custom: string | null): LoadoutForm {
  return { ...form, custom }
}

/** The rites the rite picker offers: those the crew know (`run.rites`), not the catalogue's all. */
export function riteChoices(run: RunView, catalogue: Catalogue): Piece[] {
  return knownPieces(catalogue.rites, run.rites)
}

/** The customs the custom picker offers: those the crew know (`run.customs`). */
export function customChoices(run: RunView, catalogue: Catalogue): Piece[] {
  return knownPieces(catalogue.customs, run.customs)
}

/** The form after the crew changed (an exchange, or a payment at a resting place), with `canCarry`'s rule applied
 * again: a member whose hand is now empty carries nothing, and of two members in slots now
 * holding the same item id only the earlier carries it. Unchanged, the same form comes back. */
export function reconcile(form: LoadoutForm, crew: Member[]): LoadoutForm {
  const carried = new Set<string>()
  let changed = false
  const forward = form.forward.map((slot) => {
    if (slot === null || !slot.carriesItem) return slot
    const item = held(crew, slot.member)
    if (item !== null && !carried.has(item)) {
      carried.add(item)
      return slot
    }
    changed = true
    return { ...slot, carriesItem: false }
  })
  return changed ? { ...form, forward } : form
}

/** What holds Set out back, the first that holds: no one forward, then the members in slots who
 * stayed behind since they were placed, in slot order. */
export type SetOutBlock = { kind: 'no-one' } | { kind: 'stayed-behind'; members: string[] }

/** Why the form cannot set out, or null where it can. */
export function setOutBlock(form: LoadoutForm, crew: Member[]): SetOutBlock | null {
  const slots = filled(form)
  if (slots.length === 0) return { kind: 'no-one' }
  const behind = slots.filter((slot) => !walks(crew, slot.member)).map((slot) => slot.member)
  if (behind.length > 0) return { kind: 'stayed-behind', members: behind }
  return null
}

/** The request for a form nothing holds back (`setOutBlock`): the filled slots in slot order. */
export function toSetOutRequest(form: LoadoutForm): SetOutRequest {
  return {
    forward: filled(form).map((slot) => ({
      member: slot.member,
      stance: slot.stance,
      carries_item: slot.carriesItem,
    })),
    rite: form.rite,
    customs: form.custom === null ? [] : [form.custom],
  }
}

/** What slot `index` may hold: each walking member, then no one. */
export function slotChoices(run: RunView, form: LoadoutForm, index: number): SlotChoice[] {
  const here = form.forward[index]?.member ?? null
  return [
    ...walking(run).map((m) => ({
      member: m.member,
      chosen: m.member === here,
      elsewhere: form.forward.some((slot, i) => i !== index && slot?.member === m.member),
    })),
    { member: null, chosen: here === null, elsewhere: false },
  ]
}

/** What a member in a slot may do with their item: carry it or leave it at camp (carrying
 * refused while another carries the same item), then the exchanges. */
export function itemChoices(run: RunView, form: LoadoutForm, member: string): ItemChoice[] {
  const exchanges = exchangeOptions(run, member)
  const slot = filled(form).find((s) => s.member === member)
  if (slot === undefined || held(run.crew, member) === null) return exchanges
  return [
    {
      kind: 'carry',
      chosen: slot.carriesItem,
      allowed: slot.carriesItem || canCarry(form, run.crew, member),
    },
    { kind: 'leave', chosen: !slot.carriesItem },
    ...exchanges,
  ]
}
