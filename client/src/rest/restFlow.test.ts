import { describe, expect, it } from 'vitest'

import type { Member, RestAction, RunView } from '../api/types'
import { actionOf, atRest, member, restAction, restingPlace, threshold } from '../testing/fixtures'
import { restStep, whyNot, withChoice, type RestChoice, type RestStep } from './restFlow'

/** Nour stayed behind with a wound: a tend never reaches them. */
const crew: Member[] = [
  member('halima', 'hem-needle'),
  member('musa', 'blue-beads', 'wounded'),
  member('daoud'),
  member('selma', 'clay-lamp', 'wounded'),
  { ...member('nour', 'tally-cord', 'lost'), wounds: [{ id: 'nour-wound', name: 'Torn Sole', cost: '' }] },
]

function run(change: Partial<RunView> = {}): RunView {
  return atRest(crew, { spares: ['salt-cake', 'salt-cake'], ...change })
}

const place = restingPlace()
const action = (id: string): RestAction => actionOf(place, id)
const scribe = (cost: number) =>
  restAction('scribe', cost, {
    kind: 'learn',
    teaches: ['salt-ring', 'count-the-shares', 'no-true-names'],
  })

function picker(step: RestStep) {
  if (!('picker' in step)) throw new Error(`expected a picker, got ${JSON.stringify(step)}`)
  return step.picker
}

/** A spare by its item, a carried item as `item@carrier`. */
function offered(step: RestStep): string[] {
  return picker(step).options.map((option) => {
    switch (option.choice) {
      case 'paid':
        return option.payment.kind === 'spare'
          ? option.payment.item
          : `${option.payment.item}@${option.payment.carrier}`
      case 'wound':
        return `${option.patient}:${option.wound}`
      case 'learned':
        return option.piece
    }
  })
}

/** The flow walked by picking, at each picker, the option whose key is next in `keys`. */
function walk(view: RunView, taken: RestAction, keys: string[]): RestStep {
  let chosen: RestChoice = {}
  let step = restStep(view, taken, chosen)
  for (const key of keys) {
    const index = offered(step).indexOf(key)
    if (index < 0) throw new Error(`${key} is not offered`)
    chosen = withChoice(chosen, picker(step).options[index])
    step = restStep(view, taken, chosen)
  }
  return step
}

describe('the picks an action needs', () => {
  it('sends a free recon and a tend of everyone at once, paying nothing', () => {
    expect(restStep(run(), action('ask-carters'), {})).toEqual({
      request: { action: 'ask-carters', paid: null },
    })
    expect(restStep(run(), action('bathhouse'), {})).toEqual({
      request: { action: 'bathhouse', paid: null },
    })
  })

  it('asks what pays a paid action: each kind of spare once, then each walker’s carried item', () => {
    const view = run({ spares: ['salt-cake', 'tally-cord', 'salt-cake'] })
    const paid = restStep(view, action('barter'), {})
    expect(picker(paid).choice).toBe('paid')
    expect(offered(paid)).toEqual([
      'salt-cake',
      'tally-cord',
      'hem-needle@halima',
      'blue-beads@musa',
      'clay-lamp@selma',
    ])
    expect(walk(view, action('barter'), ['tally-cord'])).toEqual({
      request: { action: 'barter', paid: 'tally-cord' },
    })
  })

  it('pays with a walker’s carried item, naming them as the payer', () => {
    expect(walk(run({ spares: [] }), action('barter'), ['blue-beads@musa'])).toEqual({
      request: { action: 'barter', paid: 'blue-beads', payer: 'musa' },
    })
  })

  it('offers each of two walkers carrying one kind, and the one chosen pays', () => {
    const view = run({ crew: [member('halima', 'hem-needle'), member('selma', 'hem-needle')], spares: [] })
    expect(offered(restStep(view, action('barter'), {}))).toEqual(['hem-needle@halima', 'hem-needle@selma'])
    expect(walk(view, action('barter'), ['hem-needle@selma'])).toEqual({
      request: { action: 'barter', paid: 'hem-needle', payer: 'selma' },
    })
  })

  it('asks what pays even with one thing to pay with, so no press spends an item unseen', () => {
    const emptyHanded = crew.map((m) => ({ ...m, item: null }))
    const oneSpare = run({ crew: emptyHanded })
    expect(offered(restStep(oneSpare, action('barter'), {}))).toEqual(['salt-cake'])
    expect(walk(oneSpare, action('barter'), ['salt-cake'])).toEqual({
      request: { action: 'barter', paid: 'salt-cake' },
    })
    const oneCarried = run({ crew: [member('halima', 'hem-needle')], spares: [] })
    expect(offered(restStep(oneCarried, action('barter'), {}))).toEqual(['hem-needle@halima'])
  })

  it('asks for a tend of one the payment first, then whose wound among those walking', () => {
    const view = run({ spares: ['salt-cake', 'tally-cord'] })
    const wound = walk(view, action('healer'), ['salt-cake'])
    expect(picker(wound).choice).toBe('wound')
    expect(offered(wound)).toEqual(['musa:musa-wound', 'selma:selma-wound'])
    expect(walk(view, action('healer'), ['salt-cake', 'selma:selma-wound'])).toEqual({
      request: { action: 'healer', paid: 'salt-cake', patient: 'selma', wound: 'selma-wound' },
    })
  })

  it('tends the one wound among those walking without asking, once paid', () => {
    const view = run({ crew: crew.filter((m) => m.member !== 'selma') })
    expect(walk(view, action('healer'), ['salt-cake'])).toEqual({
      request: { action: 'healer', paid: 'salt-cake', patient: 'musa', wound: 'musa-wound' },
    })
  })

  it('offers a learn only what it teaches that the crew do not know, rite or custom', () => {
    const view = run({ rites: ['salt-ring'] })
    const piece = restStep(view, scribe(0), {})
    expect(picker(piece).choice).toBe('learned')
    expect(offered(piece)).toEqual(['count-the-shares', 'no-true-names'])
    expect(walk(view, scribe(0), ['no-true-names'])).toEqual({
      request: { action: 'scribe', paid: null, learned: 'no-true-names' },
    })
    expect(restStep(run({ rites: ['salt-ring'], customs: ['no-true-names'] }), scribe(0), {})).toEqual({
      request: { action: 'scribe', paid: null, learned: 'count-the-shares' },
    })
  })

  it('asks for a paid learn the payment before the piece', () => {
    const view = run({ spares: ['salt-cake', 'tally-cord'] })
    expect(picker(restStep(view, scribe(1), {})).choice).toBe('paid')
    expect(picker(walk(view, scribe(1), ['tally-cord'])).choice).toBe('learned')
    expect(walk(view, scribe(1), ['tally-cord', 'salt-ring'])).toEqual({
      request: { action: 'scribe', paid: 'tally-cord', learned: 'salt-ring' },
    })
  })
})

describe('a choice no longer offered', () => {
  it('sends the flow back to that choice', () => {
    const view = run({ spares: ['salt-cake', 'tally-cord'], customs: ['no-true-names'] })
    const saltCake: RestChoice['paid'] = { kind: 'spare', item: 'salt-cake' }
    for (const paid of [
      { kind: 'spare', item: 'clay-lamp' }, // Selma carries it; none lies spare
      { kind: 'carried', item: 'clay-lamp', carrier: 'halima' }, // Halima carries another
      { kind: 'carried', item: 'tally-cord', carrier: 'nour' }, // Nour stayed behind
    ] satisfies RestChoice['paid'][]) {
      expect(picker(restStep(view, action('barter'), { paid })).choice).toBe('paid')
    }
    expect(
      picker(restStep(view, action('healer'), { paid: saltCake, wound: { patient: 'daoud', wound: 'x' } }))
        .choice,
    ).toBe('wound')
    expect(
      picker(restStep(view, action('healer'), { paid: saltCake, wound: { patient: 'nour', wound: 'nour-wound' } }))
        .choice,
    ).toBe('wound')
    expect(picker(restStep(view, scribe(0), { learned: 'no-true-names' })).choice).toBe('learned')
  })
})

describe('why an action is not offered', () => {
  const ids = place.actions.map((a) => a.id)
  const reasons = (view: RunView) => view.rest?.actions.map((a) => whyNot(view, a)) ?? []

  it('offers every action of an open visit with actions left and what each needs', () => {
    expect(reasons(run())).toEqual(ids.map(() => null))
  })

  it('offers no action taken already, even with none left', () => {
    const taken = restingPlace({
      actions: place.actions.map((a) => (a.id === 'barter' ? { ...a, taken: true } : a)),
    })
    expect(whyNot(run({ rest: taken }), actionOf(taken, 'barter'))).toBe('taken')
    expect(whyNot(run({ rest: taken }), actionOf(taken, 'elder'))).toBeNull()
    const spent = { ...taken, actions_left: 0 }
    expect(whyNot(run({ rest: spent }), actionOf(spent, 'barter'))).toBe('taken')
    expect(whyNot(run({ rest: spent }), actionOf(spent, 'elder'))).toBe('no actions left')
  })

  it('offers nothing once the visit is closed or away from a resting place', () => {
    const closed = run({ rest: restingPlace({ closed: true }) })
    expect(reasons(closed)).toEqual(ids.map(() => 'visit closed'))
    expect(whyNot(run({ rest: null }), action('barter'))).toBe('visit closed')
  })

  it('offers nothing while a telling runs', () => {
    expect(reasons(run({ phase: 'telling' }))).toEqual(ids.map(() => 'telling'))
  })

  it('offers no paid action when no spare lies and nobody walking carries anything', () => {
    // Nour, who stayed behind, still carries the tally cord: it pays nothing.
    const emptyHanded = crew.map((m) => (m.status === 'lost' ? m : { ...m, item: null }))
    const view = run({ crew: emptyHanded, spares: [] })
    expect(whyNot(view, action('barter'))).toBe('nothing to pay with')
    expect(whyNot(view, action('healer'))).toBe('nothing to pay with')
    expect(whyNot(view, action('ask-carters'))).toBeNull()
  })

  it('offers a paid action with no spare while a walker carries an item', () => {
    expect(whyNot(run({ spares: [] }), action('barter'))).toBeNull()
  })

  it('offers no tend while nobody walking is wounded', () => {
    const unhurt = run({ crew: crew.map((m) => (m.status === 'lost' ? m : { ...m, wounds: [] })) })
    expect(whyNot(unhurt, action('healer'))).toBe('nobody wounded')
    expect(whyNot(unhurt, action('bathhouse'))).toBe('nobody wounded')
  })

  it('offers no learn once the crew know everything it teaches', () => {
    const learned = run({ rites: ['salt-ring'], customs: ['no-true-names'] })
    expect(whyNot(learned, action('elder'))).toBe('nothing to learn')
    expect(whyNot(run({ rites: ['salt-ring'] }), action('elder'))).toBeNull()
  })

  it('offers a recon with nothing left to reveal in sight: the server refuses that', () => {
    const blind = run({ next: { ...threshold(), face_down: [] }, ahead: [] })
    expect(whyNot(blind, action('ask-carters'))).toBeNull()
  })
})
