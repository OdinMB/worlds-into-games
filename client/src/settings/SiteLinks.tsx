// The links out of the game: what it is, and the two legal pages, which every page of the site must
// lead to (site/promises.test.ts). A game alone has none of those pages and links its source code instead,
// which the licence asks whoever hosts a changed game to offer. Each opens in a new tab, so a story being
// told stays open.

import { book } from '../world/world'
import './settings.css'

const LINKS = import.meta.env.WITH_SITE
  ? [
      { href: '/', name: 'About this experiment' },
      { href: '/imprint/', name: 'Legal notice' },
      { href: '/privacy/', name: 'Privacy' },
    ]
  : [{ href: book.source_url, name: 'Source code' }]

export function SiteLinks() {
  return (
    <ul className="site-links">
      {LINKS.map(({ href, name }) => (
        <li key={href}>
          <a href={href} target="_blank" rel="noopener">
            {name}
            <span className="vh"> (opens a new tab)</span>
          </a>
        </li>
      ))}
    </ul>
  )
}
