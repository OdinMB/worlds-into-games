// The overview's behaviour: it wakes the server for the game ahead, shows one example at a time, and
// greets a browser that has a run. The page is whole without it.

import { countAction, countVisit } from '../analytics'
import { wake } from '../api/awake'
import { ownRun } from '../api/ownRun'

countVisit()

document.addEventListener('click', ({ target }) => {
  const host = target instanceof Element ? target.closest('a')?.hostname : undefined
  if (host === 'github.com') countAction('Source code click', {})
  if (host === 'ko-fi.com') countAction('Donate click', {})
})

// The server may be asleep and takes about a minute to wake: a visitor who reads first finds it up.
// The page itself says nothing about it; the crew pick does, where someone really waits.
void wake()

/** Shows one example at a time of those beside `tabs`, its buttons and the examples standing in the same
 * order. */
function takeTurns(tabs: HTMLElement): void {
  const buttons = [...tabs.querySelectorAll<HTMLButtonElement>('button')]
  const cases = [...tabs.parentElement!.querySelectorAll<HTMLElement>(':scope > .case')]
  const show = (index: number) => {
    buttons.forEach((button, at) => button.setAttribute('aria-pressed', String(at === index)))
    cases.forEach((example, at) => {
      example.hidden = at !== index
    })
  }
  buttons.forEach((button, at) => button.addEventListener('click', () => show(at)))
  show(0)
  tabs.hidden = false
}

for (const tabs of document.querySelectorAll<HTMLElement>('.tabs')) takeTurns(tabs)

/** Has each game's buttons lead back to this browser's run in that game, where it has one, and otherwise
 * say what they say in the page. */
const plays = [...document.querySelectorAll<HTMLElement>('[data-play]')].map((button) => ({ button, written: button.textContent }))

// On `pageshow`, which also comes when Back returns here from a game: the page is then shown as it
// was left, and a run may have begun or ended since.
window.addEventListener('pageshow', () => {
  for (const { button, written } of plays) {
    button.textContent = ownRun(button.dataset.play) === null ? written : button.dataset.back!
  }
})
