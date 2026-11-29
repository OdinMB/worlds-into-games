// An action at the resting place taken through the book's pickers, one choice at a time, and why
// an action is not offered. The picks follow the action's kind: first what pays for it when it
// costs an item, a kind of spare or the item a walking member carries (items/holding.ts'
// `paymentOptions`; the player picks, and the request then names that member as the payer,
// ADR-0038); then for a tend of one, whose wound among those walking; for a learn, which of the
// rites and customs it teaches the crew do not know yet. A trade, a recon and a tend of everyone
// need only the payment. The payment is always asked, even with one thing to pay with, so that no
// single press spends an item unseen; any other choice with one option is made without asking. A
// choice no longer offered counts as not made. What each picker offers follows the server's rules
// (run/rest.py), so the flow ends only in a request the server takes, save one: whether a recon
// has anything left hidden in reach is the server's to know, and its refusal shows as any other.

import type { RestAction, RestActionRequest, RunView } from '../api/types'
import { paymentOptions, walking, type PaymentOption } from '../items/holding'

export interface RestChoice {
  paid?: PaymentOption
  wound?: { patient: string; wound: string }
  learned?: string
}

type PaidOption = { choice: 'paid'; payment: PaymentOption }
type WoundOption = { choice: 'wound'; patient: string; wound: string; name: string }
/** A rite or custom to learn, by id. */
type LearnedOption = { choice: 'learned'; piece: string }

export type RestOption = PaidOption | WoundOption | LearnedOption

export type RestStep =
  | { picker: { choice: RestOption['choice']; options: RestOption[] } }
  | { request: RestActionRequest }

/** Why an action is not offered. */
export type WhyNot =
  | 'visit closed'
  | 'telling'
  | 'taken'
  | 'no actions left'
  | 'nothing to pay with'
  | 'nobody wounded'
  | 'nothing to learn'

/** The choice with `option` made. */
export function withChoice(chosen: RestChoice, option: RestOption): RestChoice {
  switch (option.choice) {
    case 'paid':
      return { ...chosen, paid: option.payment }
    case 'wound':
      return { ...chosen, wound: { patient: option.patient, wound: option.wound } }
    case 'learned':
      return { ...chosen, learned: option.piece }
  }
}

/** The only option, or the one chosen while it is still offered. */
function pick<T>(options: T[], isChosen: (option: T) => boolean): T | undefined {
  return options.length === 1 ? options[0] : options.find(isChosen)
}

/** Each wound a walking member holds, as the tend's picker offers it. */
function wounds(run: RunView): WoundOption[] {
  return walking(run).flatMap((member) =>
    member.wounds.map((wound) => ({
      choice: 'wound' as const,
      patient: member.member,
      wound: wound.id,
      name: wound.name,
    })),
  )
}

/** The rites and customs the crew know, by id. */
export function knownPieces(run: RunView): ReadonlySet<string> {
  return new Set([...run.rites, ...run.customs])
}

/** What a learn teaches that the crew do not know yet, rite or custom. */
function unlearned(run: RunView, teaches: string[]): string[] {
  const known = knownPieces(run)
  return teaches.filter((piece) => !known.has(piece))
}

/** Whether `chosen` is the payment `option`: the same spare kind, or the same walker's item. */
function samePayment(option: PaymentOption, chosen: PaymentOption | undefined): boolean {
  if (chosen === undefined || option.kind !== chosen.kind || option.item !== chosen.item) return false
  return option.kind === 'spare' || (chosen.kind === 'carried' && option.carrier === chosen.carrier)
}

/** What the request names for a payment: the item paid, and for a carried one its carrier. */
function paying(payment: PaymentOption): Pick<RestActionRequest, 'paid' | 'payer'> {
  return payment.kind === 'spare' ? { paid: payment.item } : { paid: payment.item, payer: payment.carrier }
}

/** The next picker of the action's flow, or the finished request. */
export function restStep(run: RunView, action: RestAction, chosen: RestChoice): RestStep {
  let request: RestActionRequest = { action: action.id, paid: null }
  if (action.cost > 0) {
    const options: PaidOption[] = paymentOptions(run).map((payment) => ({ choice: 'paid', payment }))
    const chosenOne = options.find((option) => samePayment(option.payment, chosen.paid))
    if (chosenOne === undefined) return { picker: { choice: 'paid', options } }
    request = { ...request, ...paying(chosenOne.payment) }
  }
  const effect = action.effect
  switch (effect.kind) {
    case 'trade':
    case 'recon':
      return { request }
    case 'tend':
      return effect.scope === 'all' ? { request } : tendStep(run, request, chosen)
    case 'learn':
      return learnStep(run, effect.teaches, request, chosen)
  }
}

function tendStep(run: RunView, request: RestActionRequest, chosen: RestChoice): RestStep {
  const options = wounds(run)
  const wound = pick(
    options,
    (option) => option.patient === chosen.wound?.patient && option.wound === chosen.wound.wound,
  )
  if (wound === undefined) return { picker: { choice: 'wound', options } }
  return { request: { ...request, patient: wound.patient, wound: wound.wound } }
}

function learnStep(
  run: RunView,
  teaches: string[],
  request: RestActionRequest,
  chosen: RestChoice,
): RestStep {
  const options: LearnedOption[] = unlearned(run, teaches).map((piece) => ({ choice: 'learned', piece }))
  const piece = pick(options, (option) => option.piece === chosen.learned)
  if (piece === undefined) return { picker: { choice: 'learned', options } }
  return { request: { ...request, learned: piece.piece } }
}

/** Why `action` is not offered at the resting place, or null when it is. */
export function whyNot(run: RunView, action: RestAction): WhyNot | null {
  if (run.rest === null || run.rest.closed) return 'visit closed'
  if (run.phase === 'telling') return 'telling'
  if (action.taken) return 'taken'
  if (run.rest.actions_left <= 0) return 'no actions left'
  if (action.cost > 0 && paymentOptions(run).length === 0) return 'nothing to pay with'
  const effect = action.effect
  switch (effect.kind) {
    case 'trade':
    case 'recon':
      return null
    case 'tend':
      return wounds(run).length > 0 ? null : 'nobody wounded'
    case 'learn':
      return unlearned(run, effect.teaches).length > 0 ? null : 'nothing to learn'
  }
}
