// The sound's controls, held by a popover (book/ControlsPopover.tsx): a switch for all of it, and
// how loud the music with its wind and the effects are. Each acts at once and is kept in this browser
// (audio/sound.ts). Switching sound on, and letting the effects' slider go, sound the small sound of a
// choice, so the player hears how loud it is; the music's level is heard in the music.

import './settings.css'

import type { Ref, RefCallback } from 'react'

import { player } from '../audio/player'
import { LOUDEST, setSound, useSound } from '../audio/sound'
import { words } from '../world/world'

function hear(): void {
  player.play({ kind: 'choice' })
}

/** The browser's own `change`: on letting the slider go, and after each key. React's `onChange` is
 * the `input` event, which comes all along a drag. */
const hearOnLetGo: RefCallback<HTMLInputElement> = (slider) => {
  slider?.addEventListener('change', hear)
  return () => slider?.removeEventListener('change', hear)
}

interface VolumeProps {
  label: string
  value: number
  onSet: (value: number) => void
  sliderRef?: Ref<HTMLInputElement>
}

function Volume({ label, value, onSet, sliderRef }: VolumeProps) {
  return (
    <label className="snd-row">
      <span>{label}</span>
      <span className="snd-strip">
        <input
          ref={sliderRef}
          type="range"
          min={0}
          max={LOUDEST}
          value={value}
          aria-label={label}
          aria-valuetext={value === 0 ? 'off' : `${value} of ${LOUDEST}`}
          onChange={(event) => onSet(event.target.valueAsNumber)}
        />
      </span>
      <span className="snd-now" aria-hidden="true">
        {value === 0 ? 'off' : value}
      </span>
    </label>
  )
}

export function SoundControls() {
  const { on, music, effects } = useSound()
  return (
    <div className="snd">
      <button
        type="button"
        role="switch"
        aria-checked={on}
        className="snd-switch"
        onClick={() => {
          setSound({ on: !on })
          if (!on) hear()
        }}
      >
        <span>Sound</span>
        <span className="snd-on" aria-hidden="true">
          <i className="pin" />
          <span>{on ? 'On' : 'Off'}</span>
        </span>
      </button>
      <Volume label={words.music} value={music} onSet={(value) => setSound({ music: value })} />
      <Volume
        label="Effects"
        value={effects}
        onSet={(value) => setSound({ effects: value })}
        sliderRef={hearOnLetGo}
      />
    </div>
  )
}
