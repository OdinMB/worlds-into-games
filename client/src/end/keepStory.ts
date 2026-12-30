// One finished run into a file on the player's device (ADR-0071): its crossings are read again, the pictures
// and faces fetched, the page written (end/keptPage.ts) and handed to the browser as a download. All or
// nothing: whatever does not arrive ends it with nothing saved, since nobody could tell a page with a part
// missing from a whole one. Nothing is sent to the server but the reading of the crossings.

import { getPast } from '../api/client'
import type { PastView } from '../api/types'
import type { EndedRun } from '../book/bookData'
import { fileOf, type PictureRef } from '../world/pictures'
import { book } from '../world/world'
import { fileData, pictureData, type PictureSize } from './embed'
import { KEPT_COLOURS, keptPage, type KeptColour, type KeptStory } from './keptPage'

/** The look's colours, as the page the player is on has them. */
function coloursNow(): KeptStory['colours'] {
  const style = getComputedStyle(document.documentElement)
  const colours = KEPT_COLOURS.map((colour) => [colour, style.getPropertyValue(`--color-${colour}`).trim()])
  return Object.fromEntries(colours) as Record<KeptColour, string>
}

/** The run's crossings read again, one after another. */
async function readAgain(run: EndedRun): Promise<PastView[]> {
  const pasts: PastView[] = []
  for (const index of run.history.keys()) pasts.push(await getPast(run.id, index))
  return pasts
}

/** The world's picture of a thing, or null where it has none. */
async function pictured(of: PictureRef, size: PictureSize, ground: string): Promise<string | null> {
  const url = fileOf(of)
  return url === undefined ? null : pictureData(url, size, ground)
}

/** Everything the page of `run` is written from. */
async function gathered(run: EndedRun): Promise<KeptStory> {
  const pasts = await readAgain(run)
  // Taken in only here: imported at the top, the look's styles would load before those of the spreads, which
  // they must follow (main.tsx).
  const { faces } = await import('@look')
  const colours = coloursNow()
  const [plates, figures, title, text] = await Promise.all([
    Promise.all(run.history.map(({ challenge }) => pictured({ kind: 'challenge', id: challenge }, { width: 720 }, colours.sand))),
    Promise.all(run.crew.map(({ member }) => pictured({ kind: 'crew', id: member }, { height: 300 }, colours.sand))),
    fileData(faces.title),
    fileData(faces.text),
  ])
  const address = location.origin + location.pathname
  return { run, pasts, plates, figures, colours, faces: { title, text }, address }
}

/** The file's name for a game called `title`: its letters without their accents, its digits, and hyphens. */
export function fileName(title: string): string {
  const words = title.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().match(/[a-z0-9]+/g) ?? []
  return [...words, 'story.html'].join('-')
}

/** How long the browser has to take the file; some ask the player first. */
const TAKEN_MS = 60_000

/** Hands `page` to the browser as a file to keep. */
function download(page: string, name: string): void {
  const url = URL.createObjectURL(new Blob([page], { type: 'text/html;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), TAKEN_MS)
}

/** Saves the story of `run` as one page. It rejects, with nothing saved, where any part does not arrive; a
 * server asleep is waited for, however long that takes. */
export async function keepStory(run: EndedRun): Promise<void> {
  download(keptPage(await gathered(run)), fileName(book.title))
}
