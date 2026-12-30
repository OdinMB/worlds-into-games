// The bookmark tabs along the top of the book, the ones `tabsFor` puts on show: on the road
// History, Rest while the crew stand at a resting place whose visit is open, Challenge, Crew,
// Items, Rites & Customs, and Settings, drawn as a cut-paper gear named for a screen reader; once
// the run has ended, History and The End, and the gear as a button (settings/GearButton.tsx). The
// open one is raised in terracotta. While a threshold is told the Challenge tab opens the step the
// reader last opened.

import type { ReactNode } from 'react'

import { kinds, titled, words } from '../world/world'
import type { Tab } from './route'

const LABELS: Readonly<Record<Tab, string>> = {
  history: 'History',
  rest: 'Rest',
  challenge: 'Challenge',
  crew: 'Crew',
  items: 'Items',
  rites: words.rites_and_customs ?? `${titled(kinds.rite.many)} & ${titled(kinds.custom.many)}`,
  settings: 'Settings',
  end: 'The End',
}

/** The gear's outline: eight square-cut teeth round a wheel. */
const GEAR = Array.from({ length: 8 }, (_, k) =>
  [-13, -8, 8, 13]
    .map((offset, j) => {
      const angle = ((k * 45 + offset) * Math.PI) / 180
      const radius = j === 0 || j === 3 ? 32 : 45
      return `${(50 + radius * Math.cos(angle)).toFixed(1)},${(50 + radius * Math.sin(angle)).toFixed(1)}`
    })
    .join(' '),
).join(' ')

/** The Settings tab's picture: a sand cut-paper gear with a terracotta hub. */
export function Gear() {
  return (
    <svg className="gear" viewBox="0 0 100 100" aria-hidden="true">
      <polygon points={GEAR} style={{ fill: 'var(--sky)' }} stroke="#5A3A24" strokeWidth="4" strokeLinejoin="round" />
      <circle cx="50" cy="50" r="13" style={{ fill: 'var(--terra)' }} stroke="#5A3A24" strokeWidth="4" />
    </svg>
  )
}

export function Tabs({
  tabs,
  open,
  challenge,
  children,
}: {
  tabs: Tab[]
  open: Tab
  challenge: string
  /** Stands last among the tabs: the gear, where there is no Settings tab. */
  children?: ReactNode
}) {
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
          {tab === 'settings' ? (
            <>
              <Gear />
              <span className="vh">{LABELS[tab]}</span>
            </>
          ) : (
            LABELS[tab]
          )}
        </a>
      ))}
      {children}
    </nav>
  )
}
