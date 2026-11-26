export type Tab = 'history' | 'challenge' | 'camp'

const TABS: { tab: Tab; label: string }[] = [
  { tab: 'history', label: 'History' },
  { tab: 'challenge', label: 'Challenge' },
  { tab: 'camp', label: 'Camp' },
]

/** The book's three tabs, as plain buttons for now; milestone 3 makes them bookmarks. */
export function Tabs({ current, onSelect }: { current: Tab; onSelect: (tab: Tab) => void }) {
  return (
    <nav className="mx-auto flex max-w-6xl gap-2 px-6 pt-6 text-umber">
      {TABS.map(({ tab, label }) => (
        <button
          key={tab}
          type="button"
          aria-pressed={tab === current}
          onClick={() => onSelect(tab)}
          className={`rounded border px-3 py-1 ${
            tab === current ? 'border-terracotta bg-ochre/40' : 'border-far'
          }`}
        >
          {label}
        </button>
      ))}
    </nav>
  )
}
