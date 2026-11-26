// How a page is on show: open to the reader, held still under a turning leaf, or a copy drawn
// on one of the leaf's faces. Only a live page takes input or opens a picker.

import { createContext, useContext } from 'react'

export type PageMode = 'live' | 'still' | 'copy'

export const PageModeContext = createContext<PageMode>('live')

export function usePageMode(): PageMode {
  return useContext(PageModeContext)
}
