// The bookmark tabs along the top of the book, the ones `tabsFor` puts on show: on the road
// History, Rest while the crew stand at a resting place whose visit is open, Challenge, Crew,
// Items, and Rites & Customs; once the run has ended, History and The End. The open one is raised
// in terracotta. While a threshold is told the Challenge tab opens the step the reader last
// opened.

import type { Tab } from './route'

const LABELS: Readonly<Record<Tab, string>> = {
  history: 'History',
  rest: 'Rest',
  challenge: 'Challenge',
  crew: 'Crew',
  items: 'Items',
  rites: 'Rites & Customs',
  end: 'The End',
}

export function Tabs({ tabs, open, challenge }: { tabs: Tab[]; open: Tab; challenge: string }) {
  return (
    <nav className="tabs" aria-label="Bookmarks">
      {tabs.map((tab) => (
        <a
          key={tab}
          className={`tab ${tab === open ? 'on' : ''}`}
          data-tab={tab}
          href={tab === 'challenge' ? challenge : `#${tab}`}
          aria-current={tab === open ? 'page' : undefined}
        >
          {LABELS[tab]}
        </a>
      ))}
    </nav>
  )
}
