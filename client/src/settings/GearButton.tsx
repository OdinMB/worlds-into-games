// The gear where the book has no Settings tab, on the crew pick and at the run's end: it stands in
// the tab's place with the tab's look, and opens the sound's controls and the links out of the game
// on itself, since the game sounds there too.

import './settings.css'

import { Gear } from '../book/Tabs'
import { usePicker } from '../book/usePicker'
import { SiteLinks } from './SiteLinks'
import { SoundControls } from './SoundControls'

export function GearButton() {
  const { toggle, picker } = usePicker()
  const controls = (
    <>
      <SoundControls />
      <SiteLinks />
    </>
  )
  return (
    <>
      <button
        type="button"
        className="tab"
        data-tab="settings"
        aria-label="Settings"
        aria-haspopup="dialog"
        onClick={(event) => toggle(event.currentTarget, { label: 'Settings', controls })}
      >
        <Gear />
      </button>
      {picker}
    </>
  )
}
