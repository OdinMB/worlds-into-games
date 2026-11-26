// The bookmark tabs along the top of the book: History, Challenge and Camp, the open one raised in
// terracotta. While a threshold is told the Challenge tab opens the step the reader last opened.

import type { Tab } from './route'

const TABS: { tab: Tab; label: string }[] = [
  { tab: 'history', label: 'History' },
  { tab: 'challenge', label: 'Challenge' },
  { tab: 'camp', label: 'Camp' },
]

export function Tabs({ open, challenge }: { open: Tab; challenge: string }) {
  return (
    <nav className="tabs" aria-label="Bookmarks">
      {TABS.map(({ tab, label }) => (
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
