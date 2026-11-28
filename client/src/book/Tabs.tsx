// The bookmark tabs along the top of the book: History, Challenge, Crew, Items, and Rites &
// Customs, the open one raised in terracotta. While a threshold is told the Challenge tab opens the
// step the reader last opened. Once the run has ended, the road is over: History and The End.

import type { Tab } from './route'

const ON_THE_ROAD: { tab: Tab; label: string }[] = [
  { tab: 'history', label: 'History' },
  { tab: 'challenge', label: 'Challenge' },
  { tab: 'crew', label: 'Crew' },
  { tab: 'items', label: 'Items' },
  { tab: 'rites', label: 'Rites & Customs' },
]

const AT_THE_END: { tab: Tab; label: string }[] = [
  { tab: 'history', label: 'History' },
  { tab: 'end', label: 'The End' },
]

export function Tabs({ open, challenge, ended }: { open: Tab; challenge: string; ended: boolean }) {
  return (
    <nav className="tabs" aria-label="Bookmarks">
      {(ended ? AT_THE_END : ON_THE_ROAD).map(({ tab, label }) => (
        <a
          key={tab}
          className={`tab ${tab === open ? 'on' : ''}`}
          data-tab={tab}
          href={tab === 'challenge' ? challenge : `#${tab}`}
          aria-current={tab === open ? 'page' : undefined}
        >
          {label}
        </a>
      ))}
    </nav>
  )
}
