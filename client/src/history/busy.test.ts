import { describe, expect, it } from 'vitest'

import type { Catalogue, HistoryEntry, Piece, RestLine, RestLineOf, RevealedClue, RevealedPart } from '../api/types'
import { names } from '../book/names'
import { crewEntry, entry, restLine, visited } from '../testing/fixtures'
import { foldsStayedBehind, isBusy, leftOut } from './busy'
const piece = (id: string, name: string): Piece => ({ id, name, description: '', picture: null })

/** Names as long as the shipped content's. */
const named = names({
  crew: [crewEntry('musa', 'Musa')],
  items: [
    piece('palm-rope', 'Coil of Palm Rope'),
    piece('cargo-salt-cake', 'Cake of Cargo Salt'),
    piece('letter-of-passage', 'Letter of Passage'),
    piece('purse-of-copper', 'Purse of Copper'),
    piece('blue-beads', 'String of Blue Beads'),
  ],
  stances: [],
  rites: [piece('salt-ring', 'Salt Ring')],
  customs: [piece('no-whistling-after-dark', 'We never whistle after dark')],
} satisfies Catalogue)

/** Free actions whose words take one line each. */
const trade = restLine('trade', { gained: ['palm-rope'] })
const learn = restLine('learn', { learned: 'salt-ring' })
const clue = (wording: string): RevealedClue => ({ index: 4, name: 'The Fifth Well', wording })
const part = (facts: string): RevealedPart => ({
  index: 4,
  name: 'The Fifth Well',
  slot: 'asks',
  label: 'What it asks',
  facts,
})
const recon = (finds: Partial<RestLineOf<'recon'>>) => restLine('recon', finds)

// a consequence as the content writes one: a sentence of about a hundred characters
const LONG = 'The well sends a walker’s empty words after them, and every word they say comes back late.'
const LONG_CLUE = 'A carter at the last well said a night guest came to his fire once, and he never learned his name.'

/** A crossing with these lines, and a visit before it that took `taken` (none: no visit). */
function crossing(lines: Partial<HistoryEntry>, taken: RestLine[] = []): HistoryEntry {
  return { ...(taken.length > 0 ? visited(3, taken) : entry(3)), ...lines }
}

describe('isBusy', () => {
  it('counts a line by the lines its words take: two long consequences fit, an action more does not', () => {
    const two = crossing({ gained: [LONG], lost: [LONG] })
    expect(isBusy(two, named)).toBe(false)
    expect(isBusy(crossing({ gained: [LONG], lost: [LONG] }, [learn]), named)).toBe(true)
  })

  it('counts the visit’s rule as a line: five short lines with a visit fit, six do not', () => {
    const five = crossing({ gained: ['a'], lost: ['b', 'c'] }, [trade, learn])
    expect(isBusy(five, named)).toBe(false)
    expect(isBusy(crossing({ gained: ['a'], lost: ['b', 'c'] }, [trade, learn, trade]), named)).toBe(true)
  })

  it('measures each action by the words History writes for it, the item paid and the content’s long names', () => {
    // "Gained Letter of Passage and Purse of Copper for the Cake of Cargo Salt." runs to two
    const paidTrade = restLine('trade', {
      paid: 'cargo-salt-cake',
      gained: ['letter-of-passage', 'purse-of-copper'],
    })
    // "Learned We never whistle after dark, paying the String of Blue Beads." runs to two
    const paidLearn = restLine('learn', { paid: 'blue-beads', learned: 'no-whistling-after-dark' })
    expect(isBusy(crossing({ gained: [LONG] }, [paidTrade]), named)).toBe(false)
    expect(isBusy(crossing({ gained: [LONG] }, [paidTrade, paidLearn]), named)).toBe(true)
    // "Ask Where the Herds Have Been, for the String of Blue Beads:" runs to two, its find to one
    const paidRecon = recon({
      name: 'Ask Where the Herds Have Been',
      paid: 'blue-beads',
      clues: [clue('It drinks at dusk.')],
    })
    expect(isBusy(crossing({ gained: ['a'], lost: ['b'] }, [paidRecon]), named)).toBe(false)
    expect(isBusy(crossing({ gained: ['a'], lost: ['b'] }, [trade, paidRecon]), named)).toBe(true)
  })

  it('counts Given up by the length of its names', () => {
    // "Tended Musa’s Torn Sole, paying the Cake of Cargo Salt." runs to two
    const tend = restLine('tend', { paid: 'cargo-salt-cake', tended: [{ member: 'musa', wound: 'Torn Sole' }] })
    const short = crossing({ gained: ['a'], lost: ['b'], spent: ['Frame Drum'] }, [tend])
    expect(isBusy(short, named)).toBe(false)
    expect(isBusy({ ...short, spent: ['Coil of Palm Rope', 'Clay Oil Lamp'] }, named)).toBe(true)
  })

  it('counts a recon with each of its finds, each by the lines its words take', () => {
    const base = { gained: ['a'], lost: ['b'] }
    expect(isBusy(crossing(base, [trade, recon({ clues: [clue('It drinks at dusk.')] })]), named)).toBe(false)
    expect(isBusy(crossing(base, [trade, recon({ clues: [clue(LONG_CLUE)] })]), named)).toBe(true)
    expect(isBusy(crossing(base, [trade, recon({ face_up: [part('Salt.')] })]), named)).toBe(false)
    expect(
      isBusy(
        crossing(base, [trade, recon({ face_up: [part('Salt.')], clues: [clue('It drinks at dusk.')] })]),
        named,
      ),
    ).toBe(true)
  })

  it('counts nothing for a visit that took no action', () => {
    const six = { gained: ['a', 'b', 'c'], lost: ['d', 'e', 'f'] }
    expect(isBusy({ ...visited(3, []), ...six }, named)).toBe(false)
  })
})

describe('foldsStayedBehind', () => {
  it('folds who stayed behind into the chip once the compact headline would outgrow its room', () => {
    // three Gained and Lost lines and three left behind ran past the reckoned room at 844x390
    const crowd = crossing({ gained: ['a'], lost: ['b', 'c'], stayed_behind: ['musa', 'nour', 'idir'] })
    expect(foldsStayedBehind(crowd)).toBe(true)
    expect(leftOut(crowd)).toBe('gained and lost in full · 3 stayed behind')
    // three lines and one left behind still fit
    const one = crossing({ gained: ['a'], lost: ['b', 'c'], stayed_behind: ['musa'] })
    expect(foldsStayedBehind(one)).toBe(false)
    expect(leftOut(one)).toBe('gained and lost in full')
    expect(foldsStayedBehind(crossing({ gained: ['a', 'b', 'c', 'd', 'e'] }))).toBe(false)
  })
})

describe('leftOut', () => {
  it('names what the compact page leaves out of a busy entry, for its chip', () => {
    const tend = restLine('tend', { tended: [{ member: 'musa', wound: 'Torn Sole' }] })
    expect(leftOut(crossing({ spent: ['Rope'] }, [trade, learn]))).toBe('given up · 2 actions')
    expect(leftOut(crossing({}, [tend]))).toBe('1 action')
    expect(leftOut(crossing({ gained: [LONG], lost: [LONG] }))).toBe('gained and lost in full')
    expect(leftOut({ ...visited(3, []), gained: [LONG] })).toBe('gained and lost in full')
  })
})
