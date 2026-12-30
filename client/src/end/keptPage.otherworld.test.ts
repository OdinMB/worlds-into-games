// @vitest-environment jsdom
// The kept page in a world that is not Salt Caravan: the heist, played alone (vitest.config.ts).
import { expect, it } from 'vitest'

import { endedRun, entry, keptStory, member, pastStep, pastView, restLine } from '../testing/fixtures'
import { SALT_CARAVANS_OWN } from '../testing/ownWords'
import { book, catalogue, words } from '../world/world'
import { keptPage } from './keptPage'

const five = catalogue.crew.slice(0, 5)
const learned = catalogue.customs[0]!
const past = pastView(
  pastStep(0, 'A Knock', [{ actor: five[0]!.id, line: 'It happens.' }]),
  { epilogue: 'The door shuts.', debrief: [{ member: five[1]!.id, line: 'Well.' }] },
  'A door.',
)
const rest = {
  place: 'marigold',
  name: 'The Marigold',
  taken: [restLine('learn', { learned: learned.id }), restLine('recon')],
}
const run = endedRun(five.map(({ id }) => member(id)), { history: [entry(0), { ...entry(1), rest }] })
const page = keptPage(keptStory(run, [past, past]))

it('is told in the heist’s words, with none of Salt Caravan’s', () => {
  const { title, body } = new DOMParser().parseFromString(page, 'text/html')
  expect(title).toContain(book.title)
  const own = [book.title, words.arrived_title, words.arrived, words.play_link, learned.name]
  for (const text of [...own, ...five.flatMap(({ name, old_trade }) => [name, old_trade])]) {
    expect(body.textContent).toContain(text)
  }
  expect(page).not.toMatch(SALT_CARAVANS_OWN)
})
