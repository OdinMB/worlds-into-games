// The finished run as one HTML document that needs nothing but itself: the game and the crew, each crossing
// as it was told, the ending, and a link to the game. It is written from what the player was already shown,
// less two things: what a recon found, which would spoil a threshold for whoever is sent the page, and the
// run's id, which opens the run on the server. Nothing is loaded when it opens, and its policy forbids it.
// Its styles, for the class names used here: keptPage.css.

import type { HistoryEntry, PastView, RestLine } from '../api/types'
import type { EndedRun } from '../book/bookData'
import { consequenceLabel, names, ordinal, speaksOf, type Names } from '../book/names'
import { QUIET } from '../book/paper'
import { fromParts, type Step } from '../episode/playback'
import { takenWords } from '../rest/words'
import { book, catalogue, words, type Colour } from '../world/world'
import { crewLine, endLine, endTitle } from './ending'
import { html, raw, type Markup, type Value } from './html'
import styles from './keptPage.css?raw'

/** The look's colours the page is drawn in, as keptPage.css names them. */
export const KEPT_COLOURS = ['sand', 'kraft', 'soot', 'mid', 'umber', 'terracotta', 'sage'] as const satisfies readonly Colour[]

export type KeptColour = (typeof KEPT_COLOURS)[number]

/** What the page is written from. Every picture and face is a `data:` address. */
export interface KeptStory {
  run: EndedRun
  /** The crossings read again, one for each entry of the run's history, in its order. */
  pasts: PastView[]
  /** Each crossing's picture, in the same order; null where the world has none. */
  plates: (string | null)[]
  /** Each crew member's figure, in the order of the run's crew; null where the world has none. */
  figures: (string | null)[]
  colours: Readonly<Record<KeptColour, string>>
  /** The look's two fonts, for titles and for the text. */
  faces: { title: string; text: string }
  /** Where the game is played, for the link at the foot. */
  address: string
}

const POLICY = "default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'"

const NOTHING: Value = []

function stylesheet({ colours, faces }: KeptStory): Markup {
  const face = (family: string, address: string) =>
    `@font-face{ font-family:'${family}'; src:url("${address}") format('woff2'); }`
  const set = KEPT_COLOURS.map((colour) => `--${colour}:${colours[colour]};`)
  return raw([`:root{ ${set.join(' ')} }`, face('Kept Title', faces.title), face('Kept Text', faces.text), styles].join('\n'))
}

function head(story: KeptStory): Markup {
  return html`<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${POLICY}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${book.title}: ${endTitle(story.run)}</title>
<style>${stylesheet(story)}</style>
</head>`
}

/** The game, how the run ended, and the crew who walked it. */
function opening({ run, figures }: KeptStory, named: Names): Markup {
  const crew = run.crew.map(({ member }, i) => {
    const figure = figures[i]
    const picture = figure === null ? NOTHING : html`<img src="${figure}" alt="">`
    const trade = named.member(member)?.old_trade ?? ''
    return html`<li>${picture}<span class="name">${named.crew(member)}</span><span class="trade">${trade}</span></li>`
  })
  return html`
<header>
<h1>${book.title}</h1>
<p class="outcome">${endTitle(run)}</p>
<ul class="crew">${crew}</ul>
</header>`
}

/** An action taken at a resting place; of a recon only its name, never what it found. */
function actionLine(line: RestLine, named: Names): string {
  return line.kind === 'recon' ? `${line.name}.` : takenWords(line, named).said
}

/** The visit to the resting place before a crossing, where the crew took an action there. */
function visit({ rest }: HistoryEntry, named: Names): Value {
  if (rest === null || rest.taken.length === 0) return NOTHING
  return html`
<section class="rest">
<h3>${rest.name}</h3>
${rest.taken.map((line) => html`<p>${actionLine(line, named)}</p>`)}
</section>`
}

/** Who, then their line: a beat of a step, or what one of the crew said. */
function beat(who: string, line: string): Markup {
  return html`<div class="beat"><p class="who">${who}</p><p>${line}</p></div>`
}

/** What a step ended with. */
function outcome({ consequence }: Step, { challenge }: PastView, named: Names): Markup {
  if (consequence === null) return html`<p class="quiet">${QUIET}</p>`
  const { kind, name, target } = consequence
  const whom = target === null ? '' : ` (${speaksOf(target, challenge, named)})`
  return html`<p class="mark ${kind}">${consequenceLabel(kind)} ${name}${whom}</p>`
}

function told(step: Step, past: PastView, named: Names): Markup {
  return html`
<h3>${step.title}</h3>
${step.beats.map(({ actor, line }) => beat(speaksOf(actor, past.challenge, named), line))}
${outcome(step, past, named)}`
}

/** What followed the steps: the epilogue, what was given up, who stayed behind, what the crew said. */
function aftermath({ spent, stayed_behind }: HistoryEntry, { epilogue, debrief }: PastView['told'], named: Names): Markup {
  const losses = [
    ...(spent.length === 0 ? [] : [`Given up: ${spent.join(', ')}`]),
    ...stayed_behind.map((member) => `${named.crew(member)} stayed behind.`),
  ]
  return html`
<p class="epilogue">${epilogue}</p>
${losses.map((loss) => html`<p class="mark lost">${loss}</p>`)}
${debrief.length === 0 ? NOTHING : html`<h3>What the crew said</h3>`}
${debrief.map(({ member, line }) => beat(named.crew(member), `“${line}”`))}`
}

function threshold(entry: HistoryEntry, past: PastView, plate: string | null, named: Names): Markup {
  return html`
<section class="threshold">
<p class="order">${ordinal(entry.index + 1)} threshold</p>
<h2>${entry.name}</h2>
${plate === null ? NOTHING : html`<img class="plate" src="${plate}" alt="">`}
<p class="opening">${past.challenge.opening}</p>
${fromParts(past.parts, past.told).steps.map((step) => told(step, past, named))}
${aftermath(entry, past.told, named)}
</section>`
}

function ending({ run }: KeptStory, named: Names): Markup {
  const crew = run.crew.map((member) => {
    const line = crewLine(member, run, named)
    return member.status === 'lost' ? html`<li class="stayed">${line}</li>` : html`<li>${line}</li>`
  })
  return html`
<section class="ending">
<h2>${endTitle(run)}</h2>
<p>${endLine(run)}</p>
<ul class="roll">${crew}</ul>
</section>`
}

function foot({ address }: KeptStory): Markup {
  return html`
<footer>
<p>This story was told by an AI, from one player’s choices.</p>
<p><a href="${address}">${words.play_link}</a></p>
</footer>`
}

/** The whole document, as the text of an HTML file. */
export function keptPage(story: KeptStory): string {
  const named = names(catalogue)
  const crossings = story.run.history.map((entry, i) => [
    visit(entry, named),
    threshold(entry, story.pasts[i], story.plates[i], named),
  ])
  return html`<!doctype html>
<html lang="en">
${head(story)}
<body>
<main class="sheet">${opening(story, named)}${crossings}${ending(story, named)}${foot(story)}
</main>
</body>
</html>
`.toString()
}
