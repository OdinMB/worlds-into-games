import { describe, expect, it } from 'vitest'

import type { Aftermath, Catalogue } from '../api/types'
import { names } from '../book/names'
import { crewEntry } from '../testing/fixtures'
import { BUST_LINES, COMPACT_LINES, LINE_CHARS, saidIsLong } from './said'

type Said = Aftermath['debrief'][number]

const catalogue: Catalogue = {
  crew: [crewEntry('halima', 'Halima'), crewEntry('musa', 'Musa'), crewEntry('selma', 'Selma')],
  items: [],
  stances: [],
  rites: [],
  customs: [],
}
const named = names(catalogue)

/** A remark of exactly `length` characters. */
const remark = (length: number) => 'the salt held '.repeat(Math.ceil(length / 14)).slice(0, length)

/** What a member said, sized so the compact page writes it, name and quotes included
 * (`Musa “…”`), in `written` characters. */
function saying(member: string, written: number): Said {
  return { member, line: remark(written - `${named.crew(member)} “”`.length) }
}

/** What a member said, filling exactly `lines` compact lines. */
const filling = (member: string, lines: number) => saying(member, lines * LINE_CHARS)

/** What a member said, running one character past `lines` compact lines. */
const spilling = (member: string, lines: number) => saying(member, lines * LINE_CHARS + 1)

describe('saidIsLong', () => {
  it('finds nothing said not long', () => {
    expect(saidIsLong([], named)).toBe(false)
  })

  it('writes out three short remarks and three of the calibrated length, not three of five lines each', () => {
    const short: Said[] = [
      { member: 'halima', line: 'The rope held. I said it would, and it did hold.' },
      { member: 'musa', line: 'I heard the well answer us, and I did not like it.' },
      { member: 'selma', line: 'We walk on. The salt does not care what we saw.' },
    ]
    expect(saidIsLong(short, named)).toBe(false)
    const calibrated: Said[] = [
      {
        member: 'halima',
        line: 'I kept my hand on the rope the whole way down, and when it went slack I thought we had lost the lamp, but it was the wind.',
      },
      {
        member: 'musa',
        line: 'Nobody asked me, so I will say it now: the well knew our names before we gave them, and I do not think it forgets them.',
      },
      {
        member: 'selma',
        line: 'Next time we come this way I fill every skin at the fifth well, whatever the carters say about the taste of its water.',
      },
    ]
    expect(saidIsLong(calibrated, named)).toBe(false)
    expect(saidIsLong([filling('halima', 5), filling('musa', 5), filling('selma', 5)], named)).toBe(true)
  })

  it('is long past the lines a compact page holds, not at them', () => {
    // the two beside the long remark fill their busts' lines exactly, so the bust adds nothing
    const atTheBrim = [
      filling('halima', COMPACT_LINES - 2 * BUST_LINES),
      filling('musa', BUST_LINES),
      filling('selma', BUST_LINES),
    ]
    expect(saidIsLong(atTheBrim, named)).toBe(false)
    const over = [
      filling('halima', COMPACT_LINES - 2 * BUST_LINES),
      filling('musa', BUST_LINES),
      filling('selma', BUST_LINES + 1),
    ]
    expect(saidIsLong(over, named)).toBe(true)
  })

  it('counts a short remark as tall as the speaker’s bust, not as its one line', () => {
    const besideTwoShort = (lines: number) => [filling('halima', lines), filling('musa', 1), filling('selma', 1)]
    expect(saidIsLong(besideTwoShort(COMPACT_LINES - 2 * BUST_LINES), named)).toBe(false)
    expect(saidIsLong(besideTwoShort(COMPACT_LINES - 2 * BUST_LINES + 1), named)).toBe(true)
  })

  it('is long once the busts of short remarks alone overrun the page', () => {
    const speakers = ['halima', 'musa', 'selma']
    const short = (count: number) =>
      Array.from({ length: count }, (_, i) => filling(speakers[i % speakers.length], 1))
    const bustsThatFit = Math.floor(COMPACT_LINES / BUST_LINES)
    expect(saidIsLong(short(bustsThatFit), named)).toBe(false)
    expect(saidIsLong(short(bustsThatFit + 1), named)).toBe(true)
  })

  it('wraps each remark on its own, so a remark a character over its lines takes one more', () => {
    // together these run only two characters past a line short of the page, but each spills
    // onto a line of its own; the second spills past its bust's lines, so the bust adds nothing
    const rest = COMPACT_LINES - BUST_LINES - 1
    expect(saidIsLong([filling('halima', rest), spilling('musa', BUST_LINES)], named)).toBe(false)
    expect(saidIsLong([spilling('halima', rest), spilling('musa', BUST_LINES)], named)).toBe(true)
  })

  it('counts the speaker’s name toward the length of a line', () => {
    const rest = filling('halima', COMPACT_LINES - BUST_LINES)
    // in its quotes alone this remark fills its bust's lines exactly; the name before it pushes it
    // onto one more
    const quotedFull = { member: 'musa', line: remark(BUST_LINES * LINE_CHARS - '“”'.length) }
    expect(saidIsLong([rest, quotedFull], named)).toBe(true)
    // shortened by the name and its space, the same remark fits its bust's lines
    expect(saidIsLong([rest, filling('musa', BUST_LINES)], named)).toBe(false)
  })

  it('can be long from one remark alone', () => {
    expect(saidIsLong([filling('halima', COMPACT_LINES + 1)], named)).toBe(true)
  })
})
