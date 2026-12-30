// The poster look, a film poster at night bound as a book: midnight pages, beams of light, big plain angular
// shapes with flat shadows, tall capitals. Its styles stand together here and not beside each spread
// (ADR-0066), and come after all of theirs.

import './type.css'
import './grounds.css'
import './spreads.css'

import text from '@fontsource/spectral/files/spectral-latin-400-normal.woff2?url&no-inline'
import title from '@fontsource/staatliches/files/staatliches-latin-400-normal.woff2?url&no-inline'

export { outlines } from './outlines'

/** The addresses of the two fonts a kept story is set in (end/keepStory.ts), for titles and for the text. */
export const faces: Readonly<{ title: string; text: string }> = { title, text }
