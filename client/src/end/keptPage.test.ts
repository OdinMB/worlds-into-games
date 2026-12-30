// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'

import { QUIET } from '../book/paper'
import { endedRun, entry, keptStory, member, pastStep, pastView, restLine, visited } from '../testing/fixtures'
import { catalogue, fill, words } from '../world/world'
import { keptPage, type KeptStory } from './keptPage'

const five = catalogue.crew.slice(0, 5)
const ann = five[0]!
const ben = five[1]!
const cleo = five[2]!
const item = catalogue.items[0]!
const crew = five.map(({ id }) => member(id))

const written = (story: KeptStory): Document => new DOMParser().parseFromString(keptPage(story), 'text/html')
const texts = (within: ParentNode, selector: string): (string | null)[] =>
  [...within.querySelectorAll(selector)].map((one) => one.textContent)

/** The page's two thresholds. */
function thresholds(page: Document): [Element, Element] {
  const found = [...page.querySelectorAll('.threshold')]
  expect(found).toHaveLength(2)
  return found as [Element, Element]
}

const FIRST = pastView(
  [
    ...pastStep(0, 'Title 1a', [
      { actor: ann.id, line: 'Beat 1a1.' },
      { actor: 'c', line: 'Beat 1a2.' },
    ], { name: 'Gain 1a', kind: 'gained', grave: false, target: ben.id }),
    ...pastStep(1, 'Title 1b', [{ actor: item.id, line: 'Beat 1b1.' }], {
      name: 'Loss 1b',
      kind: 'lost',
      grave: true,
      target: 'c',
    }),
  ],
  { epilogue: 'Epilogue 1.', debrief: [{ member: ann.id, line: 'Said 1a.' }, { member: ben.id, line: 'Said 1b.' }] },
  'Opening 1.',
)
const SECOND = pastView(
  [
    ...pastStep(0, 'Title 2a', [{ actor: cleo.id, line: 'Beat 2a1.' }]),
    ...pastStep(1, 'Title 2b', [{ actor: ann.id, line: 'Beat 2b1.' }], {
      name: 'Loss 2b',
      kind: 'lost',
      grave: false,
      target: null,
    }),
  ],
  { epilogue: 'Epilogue 2.', debrief: [{ member: cleo.id, line: 'Said 2.' }] },
  'Opening 2.',
)

/** Two crossings, the second after a resting place, where a trade was made and word was heard. */
const recon = restLine('recon', {
  name: 'Ask at the well',
  paid: item.id,
  face_up: [{ index: 1, name: 'Found threshold', slot: 'asks', label: 'Found label', facts: 'Found facts' }],
  clues: [{ index: 1, name: 'Clue threshold', wording: 'Clue wording' }],
})
const history = [
  { ...entry(0), spent: ['Spent 1a', 'Spent 1b'] },
  visited(1, [restLine('trade', { gained: [item.id] }), recon]),
]
const RUN = endedRun(crew, { id: 'the-id-of-this-run', history })
const STORY = keptStory(RUN, [FIRST, SECOND])

describe('the kept page', () => {
  it('tells both crossings whole, in the order they were told', () => {
    const page = written(STORY).body.textContent
    const told = [
      ...['Opening 1.', 'Title 1a', 'Beat 1a1.', 'Beat 1a2.', 'Gain 1a', 'Title 1b', 'Beat 1b1.', 'Loss 1b'],
      ...['Epilogue 1.', 'Spent 1a, Spent 1b', 'Said 1a.', 'Said 1b.'],
      ...['The Salt Market', `Gained ${item.name}.`, 'Ask at the well.'],
      ...['Opening 2.', 'Title 2a', 'Beat 2a1.', 'Title 2b', 'Beat 2b1.', 'Loss 2b', 'Epilogue 2.', 'Said 2.'],
      words.arrived,
    ]
    const places = told.map((text) => page.indexOf(text))
    expect(told.filter((_, i) => places[i] === -1)).toEqual([])
    expect(places).toEqual([...places].sort((a, b) => a - b))
  })

  it('names who acts, speaks, gains and loses: a member, a thing or the threshold itself', () => {
    const [first, second] = thresholds(written(STORY))
    const place = FIRST.challenge.name
    expect(texts(first, '.who')).toEqual([ann.name, place, item.name, ann.name, ben.name])
    expect(texts(first, '.gained')).toEqual([expect.stringContaining(`Gain 1a (${ben.name})`)])
    expect(texts(first, '.lost')[0]).toContain(`Loss 1b (${place})`)
    expect(texts(second, '.lost')).toEqual([expect.stringMatching(/Loss 2b$/)])
  })

  it('says of a step that changed nothing that it was quiet, and of no other', () => {
    const [first, second] = thresholds(written(STORY))
    expect(texts(first, '.quiet')).toEqual([])
    expect(texts(second, '.quiet')).toEqual([QUIET])
  })

  it('leaves out what a recon found, and what paid for it, and names the recon', () => {
    const page = keptPage(STORY)
    const found = ['Found threshold', 'Found label', 'Found facts', 'Clue threshold', 'Clue wording']
    expect(found.filter((text) => page.includes(text))).toEqual([])
    expect(texts(written(STORY), '.rest p')).toEqual([`Gained ${item.name}.`, 'Ask at the well.'])
  })

  it('has no resting place where the crew passed one by or took no action there', () => {
    const at = (second: typeof history) => written(keptStory({ ...RUN, history: second }, [FIRST, SECOND]))
    expect(at(history).querySelectorAll('.rest')).toHaveLength(1)
    expect(at([entry(0), visited(1, [])]).querySelectorAll('.rest')).toHaveLength(0)
  })

  it('has no heading for what the crew said where nobody spoke', () => {
    const silent = { ...FIRST, told: { ...FIRST.told, debrief: [] } }
    const [spoken, unspoken] = thresholds(written(keptStory(RUN, [FIRST, silent])))
    expect(spoken.querySelectorAll('h3')).toHaveLength(3)
    expect(unspoken.querySelectorAll('h3')).toHaveLength(2)
  })

  it('never holds the run’s id, which opens the run', () => {
    const page = keptPage(STORY)
    expect(page).toContain('Epilogue 2.')
    expect(page).not.toContain(RUN.id)
  })

  it('makes no element of a story’s text', () => {
    const hostile = '<script>alert(1)</script><img src=x onerror=alert(1)>'
    const past = pastView(
      pastStep(0, hostile, [{ actor: ann.id, line: hostile }], { name: hostile, kind: 'lost', grave: false, target: null }),
      { epilogue: hostile, debrief: [{ member: ann.id, line: hostile }] },
      hostile,
    )
    const page = written(
      keptStory({ ...RUN, history: [{ ...entry(0), name: hostile, spent: [hostile] }] }, [past], { plates: [null] }),
    )
    expect(page.querySelectorAll('script, [onerror], .threshold img')).toHaveLength(0)
    // Its name, opening, step, beat, consequence, epilogue, what was given up and what was said: all there, as text.
    expect(page.body.textContent.split(hostile)).toHaveLength(9)
  })

  it('says where a road that ended early ended, and who stayed behind where', () => {
    const lost = { ...member(ben.id, null, 'lost'), lost_at: 1 }
    const walkers = [member(ann.id), lost, member(cleo.id)]
    const run = endedRun(walkers, {
      history: [entry(0), { ...entry(1), stayed_behind: [ben.id] }],
      end: { reason: 'too-few-walk', at: 1 },
    })
    const page = written(keptStory(run, [FIRST, SECOND]))
    expect(page.title).toContain(words.failed_title)
    expect(texts(page, '.outcome, .ending h2')).toEqual([words.failed_title, words.failed_title])
    expect(texts(page, '.ending > p')).toEqual([fill(words.failed, { place: 'Threshold 1' })])
    expect(texts(page, '.roll li')).toEqual([
      fill(words.failed_member, { name: ann.name }),
      `${ben.name} stayed behind at Threshold 1.`,
      fill(words.failed_member, { name: cleo.name }),
    ])
    expect(texts(page, '.roll .stayed')).toEqual([expect.stringContaining(ben.name)])
    const [first, second] = thresholds(page)
    expect(first.textContent).not.toContain('stayed behind')
    expect(second.textContent).toContain(`${ben.name} stayed behind.`)
    expect(page.body.textContent).not.toContain(words.arrived)
  })

  it('shows each picture where it belongs, and no img for a thing without one', () => {
    const figures = [null, 'data:figure-of-the-second', null, null, null]
    const page = written(keptStory(RUN, [FIRST, SECOND], { plates: [null, 'data:plate-of-the-second'], figures }))
    const sources = (within: Element) => [...within.querySelectorAll('img')].map((img) => img.getAttribute('src'))
    expect(thresholds(page).map(sources)).toEqual([[], ['data:plate-of-the-second']])
    expect([...page.querySelectorAll('.crew li')].map(sources)).toEqual([[], ['data:figure-of-the-second'], [], [], []])
    expect(page.querySelectorAll('img')).toHaveLength(2)
  })
})

describe('the kept page loads nothing', () => {
  it('names no address but data, and the game’s in its one link', () => {
    const page = keptPage(STORY)
    const all = (pattern: RegExp) => [...page.matchAll(pattern)].map((match) => match[1])
    const sources = all(/\ssrc\s*=\s*["']?([^"'\s>]*)/g)
    const urls = all(/url\(\s*["']?([^"')]*)/g)
    expect(sources).toHaveLength(7)
    expect(urls).toHaveLength(2)
    expect([...sources, ...urls].filter((address) => !address?.startsWith('data:'))).toEqual([])
    expect(all(/href\s*=\s*["']?([^"'\s>]*)/g)).toEqual([STORY.address])
    expect(page).not.toMatch(/@import|srcset/i)
  })

  it('forbids loading before anything that could load', () => {
    const page = written(STORY)
    const policy = page.head.querySelector('meta[http-equiv="Content-Security-Policy"]')
    const directives = new Map(
      (policy?.getAttribute('content') ?? '').split(';').map((directive) => {
        const [name, ...sources] = directive.trim().split(/\s+/)
        return [name, sources]
      }),
    )
    expect(directives.get('default-src')).toEqual(["'none'"])
    const allowed = [...directives].flatMap(([name, sources]) => sources.map((source) => `${name} ${source}`))
    const harmless = ["default-src 'none'", 'img-src data:', 'font-src data:', "style-src 'unsafe-inline'"]
    expect(allowed.filter((one) => !harmless.includes(one))).toEqual([])
    const loads = [...page.querySelectorAll('style, link, script, img')]
    expect(loads.length).toBeGreaterThan(0)
    const before = loads.filter((one) => !(policy!.compareDocumentPosition(one) & Node.DOCUMENT_POSITION_FOLLOWING))
    expect(before).toEqual([])
  })
})
