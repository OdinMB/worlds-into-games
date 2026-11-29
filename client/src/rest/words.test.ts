import { describe, expect, it } from 'vitest'

import type { Catalogue, CrewMember, Piece } from '../api/types'
import { names } from '../book/names'
import { actionOf, atRest, member, restingPlace, restLine } from '../testing/fixtures'
import { costLine, costWords, takenWords, WHY_NOT } from './words'

const crewEntry = (id: string, name: string): CrewMember => ({
  id,
  name,
  old_trade: '',
  history: '',
  picture: '',
  traits: [],
  starting_item: 'clay-lamp',
})
const piece = (id: string, name: string): Piece => ({ id, name, description: '', picture: null })

const catalogue: Catalogue = {
  crew: [crewEntry('musa', 'Musa'), crewEntry('halima', 'Halima')],
  items: [piece('clay-lamp', 'Clay Oil Lamp'), piece('palm-rope', 'Coil of Palm Rope'), piece('acacia-gum', 'Lump of Acacia Gum')],
  stances: [],
  rites: [piece('salt-ring', 'Salt Ring')],
  customs: [piece('no-true-names', 'No True Names')],
}
const named = names(catalogue)

describe('costLine', () => {
  const crew = [member('musa', null, 'wounded')]
  const barter = actionOf(restingPlace(), 'barter')
  const askCarters = actionOf(restingPlace(), 'ask-carters')

  it('says only what an offered action costs', () => {
    const run = atRest(crew, { spares: ['clay-lamp'] })
    expect(costLine(run, askCarters)).toBe(costWords(askCarters))
    expect(costLine(run, barter)).toBe(costWords(barter))
  })

  it('adds why an action is not offered after its cost', () => {
    const run = atRest(crew, { spares: [] })
    expect(costLine(run, barter)).toBe(`${costWords(barter)} · ${WHY_NOT['nothing to pay with']}`)
    const spent = atRest(crew, { rest: restingPlace({ actions_left: 0 }) })
    expect(costLine(spent, askCarters)).toBe(`${costWords(askCarters)} · ${WHY_NOT['no actions left']}`)
  })

  it('leaves a taken action’s reason to its tag: only its cost', () => {
    const rest = restingPlace({
      actions: restingPlace().actions.map((a) => (a.id === 'barter' ? { ...a, taken: true } : a)),
    })
    const run = atRest(crew, { rest, spares: ['clay-lamp'] })
    expect(costLine(run, actionOf(rest, 'barter'))).toBe(costWords(barter))
  })
})

describe('takenWords', () => {
  it('names every item a trade gained, and the item it was paid with', () => {
    const { said, finds } = takenWords(
      restLine('trade', { paid: 'clay-lamp', gained: ['palm-rope', 'acacia-gum'] }),
      named,
    )
    expect(said).toContain('Coil of Palm Rope')
    expect(said).toContain('Lump of Acacia Gum')
    expect(said).toContain('Clay Oil Lamp')
    expect(finds).toEqual([])
  })

  it('names no payment for a free action', () => {
    const { said } = takenWords(restLine('trade', { gained: ['palm-rope'] }), named)
    expect(said).toContain('Coil of Palm Rope')
    expect(said).not.toContain('Clay Oil Lamp')
  })

  it('names each walker a tend closed a wound for, with the wound', () => {
    const { said } = takenWords(
      restLine('tend', {
        paid: 'clay-lamp',
        tended: [
          { member: 'musa', wound: 'Torn Sole' },
          { member: 'halima', wound: 'Burnt Hand' },
        ],
      }),
      named,
    )
    for (const word of ['Musa', 'Torn Sole', 'Halima', 'Burnt Hand', 'Clay Oil Lamp']) expect(said).toContain(word)
  })

  it('names the rite or custom a learn taught by its name', () => {
    expect(takenWords(restLine('learn', { learned: 'salt-ring' }), named).said).toContain('Salt Ring')
    expect(takenWords(restLine('learn', { learned: 'no-true-names' }), named).said).toContain('No True Names')
  })

  it('gives a recon one line, then one for each find, each with its threshold’s name', () => {
    const { said, finds } = takenWords(
      restLine('recon', {
        name: 'Ask the Date Buyers',
        paid: 'clay-lamp',
        face_up: [{ index: 3, name: 'The Lender of Shade', slot: 'asks', label: 'What it asks', facts: 'Water at the root.' }],
        clues: [{ index: 4, name: 'The Fifth Well', wording: 'It drinks at dusk.' }],
      }),
      named,
    )
    expect(said).toContain('Ask the Date Buyers')
    expect(said).toContain('Clay Oil Lamp')
    expect(finds).toHaveLength(2)
    expect(finds[0]).toContain('The Lender of Shade')
    expect(finds[0]).toContain('Water at the root.')
    expect(finds[1]).toContain('The Fifth Well')
    expect(finds[1]).toContain('It drinks at dusk.')
  })
})
