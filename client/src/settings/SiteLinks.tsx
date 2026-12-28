// The links out of the game: what it is, and the two legal pages, which every page of the site must
// lead to (site/promises.test.ts). Each opens in a new tab, so a story being told stays open.

import './settings.css'

const LINKS = [
  { href: '/', name: 'About this experiment' },
  { href: '/imprint/', name: 'Legal notice' },
  { href: '/privacy/', name: 'Privacy' },
] as const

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
