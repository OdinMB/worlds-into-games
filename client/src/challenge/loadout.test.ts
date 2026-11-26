import { describe, expect, it } from 'vitest'

import type { Member } from '../api/types'
import {
  canCarry,
  canSetOut,
  canStepForward,
  emptyLoadout,
  reconcile,
  setRite,
  setStance,
  stepBack,
  stepForward,
  toggleCarry,
  toggleCustom,
  toSetOutRequest,
  type LoadoutForm,
} from './loadout'

function member(id: string, item: string | null, status: Member['status'] = 'fresh'): Member {
  return { member: id, status, item, wounds: [], scars: [], lost_at: status === 'lost' ? 0 : null }
}

const crew: Member[] = [
  member('halima', 'hem-needle'),
  member('musa', 'hem-needle'),
  member('daoud', 'iron-spade'),
  member('selma', null),
  member('nour', 'tally-cord', 'lost'),
]

function forward(...ids: string[]): LoadoutForm {
  return ids.reduce((form, id) => stepForward(form, crew, id), emptyLoadout)
}

describe('loadout', () => {
  it('sends at most three members forward', () => {
    const three = forward('halima', 'musa', 'daoud')
    expect(three.forward).toHaveLength(3)
    expect(canStepForward(three, crew, 'selma')).toBe(false)
    expect(stepForward(three, crew, 'selma')).toEqual(three)
  })

  it('sends each member once, and never one who stayed behind', () => {
    const one = forward('halima')
    expect(canStepForward(one, crew, 'halima')).toBe(false)
    expect(forward('halima', 'halima').forward).toHaveLength(1)
    expect(canStepForward(emptyLoadout, crew, 'nour')).toBe(false)
  })

  it('needs a stance for every member before it can set out', () => {
    const form = forward('halima', 'daoud')
    expect(canSetOut(form, crew)).toBe(false)
    const one = setStance(form, 'halima', 'lead')
    expect(canSetOut(one, crew)).toBe(false)
    expect(canSetOut(setStance(one, 'daoud', 'watch'), crew)).toBe(true)
    expect(canSetOut(emptyLoadout, crew)).toBe(false)
  })

  it('carries an item id only once per threshold, and only one the member holds', () => {
    const form = toggleCarry(forward('halima', 'musa', 'selma'), crew, 'halima')
    expect(form.forward[0].carriesItem).toBe(true)
    expect(canCarry(form, crew, 'musa')).toBe(false)
    expect(toggleCarry(form, crew, 'musa')).toEqual(form)
    expect(canCarry(form, crew, 'selma')).toBe(false)
    expect(toggleCarry(form, crew, 'halima').forward[0].carriesItem).toBe(false)
  })

  it('stepping back frees the item for another member', () => {
    const form = stepBack(toggleCarry(forward('halima', 'musa'), crew, 'halima'), 'halima')
    expect(canCarry(form, crew, 'musa')).toBe(true)
  })

  it('swears at most two distinct customs, and a second toggle unswears one', () => {
    const two = toggleCustom(toggleCustom(emptyLoadout, 'no-true-names'), 'debts-said-plain')
    expect(toggleCustom(two, 'none-left-behind').customs).toEqual(two.customs)
    expect(toggleCustom(two, 'no-true-names').customs).toEqual(['debts-said-plain'])
  })

  it('drops a carry once the member’s hand is empty, and keeps the rest', () => {
    const form = toggleCarry(toggleCarry(forward('halima', 'daoud'), crew, 'halima'), crew, 'daoud')
    const emptied = crew.map((m) => (m.member === 'daoud' ? { ...m, item: null } : m))
    const after = reconcile(form, emptied)
    expect(after.forward.map((slot) => [slot.member, slot.carriesItem])).toEqual([
      ['halima', true],
      ['daoud', false],
    ])
    expect(reconcile(form, crew)).toEqual(form)
  })

  it('drops the later carry once an exchange leaves two forward members with the same item', () => {
    const form = toggleCarry(toggleCarry(forward('halima', 'daoud'), crew, 'halima'), crew, 'daoud')
    const doubled = crew.map((m) => (m.member === 'daoud' ? { ...m, item: 'hem-needle' } : m))
    const after = reconcile(form, doubled)
    expect(after.forward.map((slot) => [slot.member, slot.carriesItem])).toEqual([
      ['halima', true],
      ['daoud', false],
    ])
  })

  it('builds the request from the form', () => {
    const form = setRite(
      toggleCustom(
        setStance(toggleCarry(forward('daoud', 'selma'), crew, 'daoud'), 'daoud', 'lead'),
        'no-true-names',
      ),
      'salt-ring',
    )
    expect(toSetOutRequest(setStance(form, 'selma', 'watch'))).toEqual({
      forward: [
        { member: 'daoud', stance: 'lead', carries_item: true },
        { member: 'selma', stance: 'watch', carries_item: false },
      ],
      rite: 'salt-ring',
      customs: ['no-true-names'],
    })
  })
})
