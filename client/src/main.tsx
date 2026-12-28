import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// The IM Fell faces, served from the game's own origin (OFL; the licence ships in each package).
import '@fontsource/im-fell-dw-pica/400.css'
import '@fontsource/im-fell-dw-pica/400-italic.css'
import '@fontsource/im-fell-english-sc/400.css'
import '@fontsource/im-fell-english/400.css'
import '@fontsource/im-fell-english/400-italic.css'
import './index.css'
import { countVisit } from './analytics'
import App from './App.tsx'
import { wake } from './api/awake'
import { player } from './audio/player'
import { installDeckles } from './book/deckle'
import { UprightNote } from './book/UprightNote'

countVisit()

// Sound waits for the first click or key press, which browsers ask for.
player.start()

// The server may be asleep and takes about a minute to wake, so it is asked for as soon as the page
// is here, whatever the page shows first.
void wake()

// The paper outlines are written once, before the first page is drawn.
installDeckles(document.documentElement)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <UprightNote />
    <App />
  </StrictMode>,
)
