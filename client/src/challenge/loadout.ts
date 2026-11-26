// The loadout form's rules, so the page offers only what the server will take: up to three
// walking members forward, each once and each with a stance, the one item a member holds carried
// or left, an item id at most once per threshold, one rite or none, at most two distinct
// customs. The server stays the authority (run/threshold.py and the arbiter's own check).

import type { Member, SetOutRequest } from '../api/types'

export const MAX_FORWARD = 3
export const MAX_CUSTOMS = 2

export interface ForwardSlot {
  member: string
  stance: string | null
  carriesItem: boolean
}

export interface LoadoutForm {
  forward: ForwardSlot[]
  rite: string | null
  customs: string[]
}

export const emptyLoadout: LoadoutForm = { forward: [], rite: null, customs: [] }

function held(crew: Member[], member: string): string | null {
  return crew.find((m) => m.member === member)?.item ?? null
}

function walks(crew: Member[], member: string): boolean {
  const found = crew.find((m) => m.member === member)
  return found !== undefined && found.status !== 'lost'
}

export function canStepForward(form: LoadoutForm, crew: Member[], member: string): boolean {
  return (
    form.forward.length < MAX_FORWARD &&
    walks(crew, member) &&
    !form.forward.some((slot) => slot.member === member)
  )
}

export function stepForward(form: LoadoutForm, crew: Member[], member: string): LoadoutForm {
  if (!canStepForward(form, crew, member)) return form
  return { ...form, forward: [...form.forward, { member, stance: null, carriesItem: false }] }
}

export function stepBack(form: LoadoutForm, member: string): LoadoutForm {
  return { ...form, forward: form.forward.filter((slot) => slot.member !== member) }
}

function withSlot(form: LoadoutForm, member: string, change: (slot: ForwardSlot) => ForwardSlot) {
  return {
    ...form,
    forward: form.forward.map((slot) => (slot.member === member ? change(slot) : slot)),
  }
}

export function setStance(form: LoadoutForm, member: string, stance: string): LoadoutForm {
  return withSlot(form, member, (slot) => ({ ...slot, stance }))
}

/** Whether a forward member may carry their item: they hold one, and no other forward member
 * carries an item of the same id. */
export function canCarry(form: LoadoutForm, crew: Member[], member: string): boolean {
  const item = held(crew, member)
  if (item === null || !form.forward.some((slot) => slot.member === member)) return false
  return !form.forward.some(
    (slot) => slot.member !== member && slot.carriesItem && held(crew, slot.member) === item,
  )
}

export function toggleCarry(form: LoadoutForm, crew: Member[], member: string): LoadoutForm {
  const slot = form.forward.find((s) => s.member === member)
  if (slot === undefined) return form
  if (slot.carriesItem) return withSlot(form, member, (s) => ({ ...s, carriesItem: false }))
  if (!canCarry(form, crew, member)) return form
  return withSlot(form, member, (s) => ({ ...s, carriesItem: true }))
}

export function setRite(form: LoadoutForm, rite: string | null): LoadoutForm {
  return { ...form, rite }
}

export function toggleCustom(form: LoadoutForm, custom: string): LoadoutForm {
  if (form.customs.includes(custom)) {
    return { ...form, customs: form.customs.filter((c) => c !== custom) }
  }
  if (form.customs.length >= MAX_CUSTOMS) return form
  return { ...form, customs: [...form.customs, custom] }
}

/** The form after the crew changed (an exchange at the night), with `canCarry`'s rule applied
 * again: a member whose hand is now empty carries nothing, and of two forward members now
 * holding the same item id only the earlier carries it. Unchanged, the same form comes back. */
export function reconcile(form: LoadoutForm, crew: Member[]): LoadoutForm {
  const carried = new Set<string>()
  let changed = false
  const forward = form.forward.map((slot) => {
    if (!slot.carriesItem) return slot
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

export function canSetOut(form: LoadoutForm, crew: Member[]): boolean {
  return (
    form.forward.length > 0 &&
    form.forward.length <= MAX_FORWARD &&
    form.forward.every((slot) => slot.stance !== null && walks(crew, slot.member))
  )
}

/** The request for a form `canSetOut` accepts. */
export function toSetOutRequest(form: LoadoutForm): SetOutRequest {
  return {
    forward: form.forward.map((slot) => ({
      member: slot.member,
      stance: slot.stance ?? '',
      carries_item: slot.carriesItem,
    })),
    rite: form.rite,
    customs: form.customs,
  }
}
