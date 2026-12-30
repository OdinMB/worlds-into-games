import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import { countVisit } from './analytics'
import App from './App.tsx'
import { wake } from './api/awake'
import { player } from './audio/player'
import { BookBoundary } from './book/BookBoundary'
import { installDeckles } from './book/deckle'
import { UprightNote } from './book/UprightNote'
// The world's look (client/world/plugin.ts). Last, so that its styles follow every spread's.
import { outlines } from '@look'

countVisit()

// Sound waits for the first click or key press, which browsers ask for.
player.start()

// The server may be asleep and takes about a minute to wake, so it is asked for as soon as the page
// is here, whatever the page shows first.
void wake()

// The paper outlines are written once, before the first page is drawn.
installDeckles(document.documentElement, outlines)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BookBoundary>
      <UprightNote />
      <App />
    </BookBoundary>
  </StrictMode>,
)
