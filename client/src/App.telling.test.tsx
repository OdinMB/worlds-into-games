// @vitest-environment jsdom
// A telling in the whole app, from the loadout to the road beyond the threshold, with a scripted server:
// its answers are the server's own samples, and the test sends the telling's events.
import { act, cleanup, configure, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'

import App from './App'
import { heard } from './api/awake'
import { keepRun } from './api/ownRun'
import type { PastPart, RunView, TellingEvent } from './api/types'
import { names } from './book/names'
import { endingWords } from './episode/announce'
import { AGAIN, UNTOLD } from './episode/parts'
import { ScriptedSource, standInBrowser } from './testing/browser'
import { jsonAnswer } from './testing/server'
import { pasts, runs, setOuts, tellingEvents } from './testing/serverSamples'
import { catalogue, kinds, words } from './world/world'

configure({ asyncUtilTimeout: 5000 })
vi.setConfig({ testTimeout: 30_000 })

const rite = catalogue.rites[0]!
const custom = catalogue.customs[0]!
const { challenge, parts, told } = pasts[0]!

/** The run before the threshold of the sample story, knowing a rite and a custom this world has. */
const before: RunView = {
  ...tellingEvents.find((event) => event.name === 'untold')!.data.run,
  rites: [rite.id],
  customs: [custom.id],
}
const after: RunView = runs.find((run) => run.position === 1)!

/** The sample story, its beats numbered, since some of their lines are alike. */
const story = parts.map((part, i): PastPart =>
  part.name === 'beat' ? { name: 'beat', data: { ...part.data, line: `${i}: ${part.data.line}` } } : part,
)
const partsOf = (turn: number) => story.filter((part) => part.data.turn === turn)
const linesOf = (turn: number) => partsOf(turn).flatMap((part) => (part.name === 'beat' ? [part.data.line] : []))

/** The run as the server holds it, and what it was sent. */
let held: RunView
let posted: { path: string; body: unknown }[]
let leaveBrowser: () => void

beforeEach(() => {
  held = before
  posted = []
  leaveBrowser = standInBrowser()
  vi.stubGlobal('fetch', async (path: string, init?: RequestInit) => {
    if (path === '/api/health') return jsonAnswer({ status: 'ok' })
    if (init?.method === 'POST') {
      posted.push({ path, body: JSON.parse(String(init.body)) })
      held = { ...held, phase: 'telling' }
    }
    return jsonAnswer(held)
  })
  localStorage.clear()
  keepRun(before.id)
  heard()
})

afterEach(() => {
  cleanup()
  leaveBrowser()
})

/** Waits until no leaf is turning and `check` holds. */
const open = (check: () => void) =>
  waitFor(() => {
    expect(document.querySelector('.leaf')).toBeNull()
    check()
  })

const pages = () => document.querySelector('.pages')!
const heading = () => pages().querySelector('[data-start]')?.textContent
/** The lines of the beats on the open leaf, without the copies drawn only to be measured. */
const linesShown = () => [...pages().querySelectorAll('.beats > .beat .read-s')].map((line) => line.textContent)
const button = (name: string | RegExp) => screen.getByRole('button', { name })
const press = (name: string) => fireEvent.click(button(name))
const send = (...events: TellingEvent[]) =>
  act(() => {
    for (const event of events) ScriptedSource.opened.at(-1)!.send(event)
  })

/** Opens the first chip of this name and chooses this row of its picker. */
function pick(chip: string, row: string): void {
  fireEvent.click(screen.getAllByRole('button', { name: chip })[0]!)
  fireEvent.click(within(screen.getByRole('dialog')).getByText(row).closest('button')!)
}

/** The app at the threshold, or wherever `hash` leads. */
async function openApp(hash = ''): Promise<void> {
  window.location.hash = hash
  render(<App />)
  await waitFor(() => expect(document.querySelector('.pages')).not.toBeNull())
}

/** The wait, with nothing of the telling there yet. */
const waiting = () =>
  open(() => {
    expect(window.location.hash).toBe('#step-1')
    expect(button('The teller begins…').getAttribute('aria-disabled')).toBe('true')
    expect(linesShown()).toEqual([])
  })

async function setOutWithOne(): Promise<void> {
  await openApp()
  pick('Choose who: Who steps forward?', 'member-2')
  press('Set out')
  await waiting()
}

/** Reads step `turn` from its first beat, already on show, to its ending, and turns the page. */
async function readStep(turn: number): Promise<void> {
  for (const line of linesOf(turn)) {
    await open(() => expect(linesShown().at(-1)).toBe(line))
    press('Go on')
  }
  const end = partsOf(turn).find((part) => part.name === 'step-end')!
  const words = endingWords(end.data.consequence, challenge, names(catalogue))
  await open(() => expect(pages().querySelector('.conseq')?.textContent).toBe(words))
  fireEvent.click(screen.getByRole('link', { name: 'Read on' }))
}

it('is read from the loadout to the road beyond the threshold', async () => {
  await openApp()
  expect(window.location.hash).toBe('#challenge')
  pick('Choose who: Who steps forward?', 'member-2')
  pick('Choose who: Who else steps forward?', 'member-3')
  pick('Choose a stance: no stance', catalogue.stances[0]!.name)
  pick(`Change ${kinds.rite.one}: Add ${kinds.rite.a}`, rite.name)
  pick(`Change ${kinds.custom.one}: Add ${kinds.custom.a}`, custom.name)
  press('Set out')
  await waiting()
  expect(posted).toEqual([
    { path: `/api/runs/${before.id}/set-out?position=0`, body: { ...setOuts[0], rite: rite.id, customs: [custom.id] } },
  ])

  // The wait stays, whatever is pressed before there is something to read and whatever arrives (ADR-0072).
  const [title, first, ...rest] = story
  fireEvent.click(pages().querySelector('.page')!)
  send(title!)
  await waiting()
  send(first!)
  expect(button('Go on')).toBeTruthy()
  expect(pages().textContent).toContain('The teller is ready.')
  expect(linesShown()).toEqual([])
  press('Go on')
  expect(linesShown()).toEqual(linesOf(1).slice(0, 1))
  expect(button('The teller goes on…').getAttribute('aria-disabled')).toBe('true')

  send(...rest, { name: 'told', data: { ...told, run: after } })
  await readStep(1)
  await open(() => expect(heading()).toBe('The second turn'))
  await readStep(2)
  await open(() => expect(heading()).toBe('The third turn'))
  await readStep(3)

  await open(() => expect(window.location.hash).toBe('#told'))
  const crossing = after.history.at(-1)!
  for (const said of [
    told.epilogue,
    `Given up: ${crossing.spent.join(', ')}`,
    ...crossing.stayed_behind.map((member) => `${member} stayed behind.`),
    ...told.debrief.map(({ line }) => line),
  ]) {
    expect(pages().textContent).toContain(said)
  }
  press(words.go_on)
  await open(() => expect(heading()).toBe(after.next!.challenge.name))
  expect(window.location.hash).toBe('#challenge')
  expect(screen.getAllByRole('button', { name: 'Choose who: Who steps forward?' })).toHaveLength(3)
  expect(posted).toHaveLength(1)
  expect(ScriptedSource.opened.map(({ url }) => url)).toEqual([`/api/runs/${before.id}/telling`])
})

it('goes on over a further leaf where a step has more beats than its pages hold, and back again', async () => {
  await setOutWithOne()
  send(...partsOf(1))
  press('Go on')
  press('Go on')
  expect(linesShown()).toEqual(linesOf(1).slice(0, 2))
  press('Go on')
  await open(() => expect(heading()).toBe('The first step, continued'))
  expect(linesShown()).toEqual(linesOf(1).slice(2, 3))
  press('Earlier')
  await open(() => expect(linesShown()).toEqual(linesOf(1).slice(0, 2)))
})

it('turns back to the wait where the teller begins again, and keeps nothing of the first attempt', async () => {
  await setOutWithOne()
  send(...partsOf(1), ...partsOf(2))
  press('Go on')
  await readStep(1)
  await open(() => expect(linesShown()).toEqual(linesOf(2).slice(0, 1)))
  send({ name: 'retold', data: {} })
  await waiting()
  expect(pages().textContent).toContain(AGAIN)

  const [title, , second] = partsOf(1)
  send(title!, second!)
  expect(linesShown()).toEqual([])
  press('Go on')
  expect(linesShown()).toEqual(linesOf(1).slice(1, 2))
})

it('keeps the loadout of a telling that ends untold, and reads the next one from its first beat', async () => {
  await setOutWithOne()
  send(...partsOf(1).slice(0, 3))
  press('Go on')
  press('Go on')
  expect(linesShown()).toHaveLength(2)
  held = before
  send({ name: 'untold', data: { failure: 'timeout', run: before } })
  fireEvent.click(screen.getByRole('link', { name: 'Read on' }))
  await open(() => expect(window.location.hash).toBe('#told'))
  expect(pages().textContent).toContain(UNTOLD)
  press('Set out again')
  await open(() => expect(window.location.hash).toBe('#challenge'))
  expect(button('Choose who: member-2')).toBeTruthy()

  press('Set out')
  await waiting()
  expect(posted).toHaveLength(2)
  expect(posted[1]).toEqual(posted[0])
  expect(ScriptedSource.opened).toHaveLength(2)
  send(...partsOf(1))
  expect(linesShown()).toEqual([])
  press('Go on')
  expect(linesShown()).toEqual(linesOf(1).slice(0, 1))
})

it('opens again, after a reload, on the step the reader was on', async () => {
  held = { ...before, phase: 'telling' }
  await openApp('#step-2')
  // Until the stream has brought that step again there is only the wait, and the address keeps the place.
  await open(() => expect(button('The teller begins…')).toBeTruthy())
  expect(window.location.hash).toBe('#step-2')
  send(...partsOf(1), ...partsOf(2))
  await open(() => expect(linesShown()).toEqual(linesOf(2).slice(0, 1)))
  expect(heading()).toBe('The second turn')
  press('Go on')
  expect(linesShown()).toEqual(linesOf(2))
  // The step before it has been read: it opens whole, without the wait.
  window.location.hash = '#step-1'
  await open(() => expect(linesShown()).toEqual(linesOf(1).slice(0, 2)))
  expect(posted).toEqual([])
})
