// Which picture shows a thing. The book asks for one by what it shows, a kind and an id, never by an
// address; what the chosen world has a file for is that file, looked up in its `pictures/` by name, and
// the rest is drawn (ADR-0061, world/Picture.tsx). There is no list to keep: a file put into the folder
// is found.

import type { BeatEvent, Challenge } from '../api/types'
import { inFolder } from './folder'
import { catalogue } from './world'

/** The pictures of the book itself: where the crew wait between encounters, the crew on their way, the
 * frame of the stage, the token of an action, the crew setting out, and the road's three marks. */
export type BookPicture =
  | 'camp'
  | 'company'
  | 'arch'
  | 'token'
  | 'set-out'
  | 'here-mark'
  | 'rest-mark'
  | 'end-mark'

/** What a picture shows. */
export type PictureRef =
  | { kind: 'crew' | 'item' | 'gift' | 'rite' | 'custom' | 'challenge' | 'place'; id: string }
  | { kind: 'book'; id: BookPicture }

/** The folder of `pictures/` that holds a kind's files, each named by the thing's id. */
const FOLDERS: Readonly<Record<PictureRef['kind'], string>> = {
  crew: 'crew',
  item: 'items',
  gift: 'gifts',
  rite: 'rites',
  custom: 'customs',
  challenge: 'challenges',
  place: 'places',
  book: 'book',
}

const FILES = inFolder(
  import.meta.glob<string>('@world/pictures/*/*.{webp,png,svg}', {
    query: '?url&no-inline',
    import: 'default',
    eager: true,
  }),
  'pictures',
)

/** The address of the file at `path`, given without its ending: WebP before PNG before SVG. */
export function bestOf(files: ReadonlyMap<string, string>, path: string): string | undefined {
  return files.get(`${path}.webp`) ?? files.get(`${path}.png`) ?? files.get(`${path}.svg`)
}

/** The address of the world's file for a thing, or undefined where it has none. */
export function fileOf(of: PictureRef): string | undefined {
  return bestOf(FILES, `${FOLDERS[of.kind]}/${of.id}`)
}

/** What a picture id of an episode shows (`crew.<id>`, `challenge.<id>.main`), or null for a mood or a
 * vignette, which no world has a picture for. */
export function refOf(pictureId: string): PictureRef | null {
  const [, kind, id] = /^(crew|item|rite|custom|challenge)\.([^.]+)/.exec(pictureId) ?? []
  if (kind === undefined || id === undefined) return null
  return { kind: kind as 'crew' | 'item' | 'rite' | 'custom' | 'challenge', id }
}

/** A rite or a custom, where only its id is known. */
export function prepRef(id: string): { kind: 'rite' | 'custom'; id: string } {
  return { kind: catalogue.rites.some((rite) => rite.id === id) ? 'rite' : 'custom', id }
}

/** A beat's picture: the item it shows close up; else the first of its pictures; else its actor; else
 * the challenge, each only where it has a file. With none at all, the actor is drawn where they are of the
 * crew, and otherwise the challenge. `close` says that it is the item shown close up. */
export function beatPicture(
  beat: Pick<BeatEvent, 'actor' | 'pictures' | 'close_up'>,
  challenge: Pick<Challenge, 'id'>,
): { of: PictureRef; close: boolean } {
  if (beat.close_up !== null) {
    const item: PictureRef = { kind: 'item', id: beat.close_up }
    if (fileOf(item) !== undefined) return { of: item, close: true }
  }
  const actor: PictureRef = { kind: 'crew', id: beat.actor }
  const plate: PictureRef = { kind: 'challenge', id: challenge.id }
  const listed = beat.pictures.map(refOf).filter((of) => of !== null)
  const filed = [...listed, actor, plate].find((of) => fileOf(of) !== undefined)
  const drawn = catalogue.crew.some((member) => member.id === beat.actor) ? actor : plate
  return { of: filed ?? drawn, close: false }
}
