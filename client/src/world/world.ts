// The chosen world's data and words: the catalogue, so the crew pick draws before the server answers,
// the game's own sentences, and the book's title, look and loops. The file is written from the world's
// folder by `world_kit build`, never by hand, and committed; a server test holds it to the world's
// files (ADR-0060). `@world` is the folder of the world a build is made for (client/world/plugin.ts).

import file from '@world/generated/client.json'

import type { Catalogue } from '../api/types'

/** The game's own sentences, mirrored by hand from `BookWords` in
 * server/src/worlds_into_games/content/book.py. `{place}` and `{name}` in one are for `fill`. */
export interface Words {
  slow_to_wake: string
  not_reached: string
  place_lost: string
  loading: string
  loading_wait: string
  between: string
  camp_alt: string
  left_behind: string
  leaves_behind: string
  carries: string
  carries_nothing: string
  rites_and_customs: string | null
  ahead: string
  ahead_nothing: string
  ahead_used_up: string
  here: string
  end_mark: string
  end_mark_hint: string | null
  company_alt: string
  go_on: string
  rehearsal_epilogue: string
  arrived_title: string
  arrived: string
  arrived_member: string
  failed_title: string
  failed: string
  failed_member: string
  kept: string
  keep_failed: string
  play_link: string
  keep_run: string
  end_run: string
  sound_kinds: string
  music: string
}

/** What the world calls a kind of piece: *a house rule*, *house rule*, *house rules*. */
export interface Kind {
  a: string
  one: string
  many: string
}

/** The colours a look or a world may set; the others stay those of index.css. */
export type Colour =
  | 'umber'
  | 'mid'
  | 'far'
  | 'sand'
  | 'ochre'
  | 'terracotta'
  | 'kraft'
  | 'soot'
  | 'sage'
  | 'pale'

export interface Book {
  title: string
  description: string | null
  share_description: string | null
  share_alt: string | null
  /** Where the game is hosted alone, without a scheme; on the site, the site's host counts. */
  host: string | null
  /** Where a game alone links its source code. */
  source_url: string
  /** A folder of src/looks/, which the build has taken in as `@look` (ADR-0066). */
  look: string
  /** The look's colours, with the world's own over them. */
  colours: Partial<Record<Colour, string>>
  /** A loop's length, for a file that carries half a second of itself at each end (ADR-0057). */
  loops: Record<'road' | 'reading' | 'background', { seconds: number | null }>
}

export const catalogue: Catalogue = file.catalogue
export const words: Words = file.words
export const kinds: Record<'rite' | 'custom', Kind> = file.kinds
export const book: Book = file.book

/** `text` with its first letter large, as a label opens. */
export function capital(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** `text` with every word's first letter large, as a page's title: *House Rules*, *Warm-ups*. */
export function titled(text: string): string {
  return text.split(' ').map(capital).join(' ')
}

/** `text` with each `{key}` of `values` written out. */
export function fill(text: string, values: Readonly<Record<string, string>>): string {
  return text.replace(/\{(\w+)\}/g, (placeholder, key: string) => values[key] ?? placeholder)
}
