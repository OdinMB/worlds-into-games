// The paper look, the book as the shared styles draw it: torn paper, and the IM Fell faces they name, served
// from the game's own origin (OFL; the licence ships in each package).

import '@fontsource/im-fell-dw-pica/400.css'
import '@fontsource/im-fell-dw-pica/400-italic.css'
import '@fontsource/im-fell-english-sc/400.css'
import '@fontsource/im-fell-english/400.css'
import '@fontsource/im-fell-english/400-italic.css'

import title from '@fontsource/im-fell-english-sc/files/im-fell-english-sc-latin-400-normal.woff2?url&no-inline'
import text from '@fontsource/im-fell-english/files/im-fell-english-latin-400-normal.woff2?url&no-inline'

/** The shapes this look cuts otherwise than book/deckle.ts tears them: none. */
export const outlines: Readonly<Record<string, string>> = {}

/** The addresses of the two fonts a kept story is set in (end/keepStory.ts), for titles and for the text. */
export const faces: Readonly<{ title: string; text: string }> = { title, text }
