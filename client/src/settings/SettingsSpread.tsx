// The Settings spread, under the gear tab, last on the road. Left: the Settings cartouche, a
// placard on this run with its one line, and the ticket that begins a new run over it, which asks
// first (settings/BeginAnew.tsx); a refusal shows on the slip at its foot. Right: *Reading*, how
// the teller tells an encounter, a chip whose picker offers one beat at a time or all at once,
// kept in this browser (settings/pace.ts). It opens during a telling too, where the ticket waits
// and the pace may still change. Its own styles: settings/settings.css.

import './settings.css'

import { Page } from '../book/Book'
import { Pick } from '../book/controls'
import { Cartouche, Placard } from '../book/paper'
import { reading, type PageArgs } from '../book/spread'
import { usePicker } from '../book/usePicker'
import { setPace, usePace, type Pace } from './pace'
import { BeginAnew } from './BeginAnew'

/** Each pace as the picker offers it, the default first: its name and a line on what it does. */
const PACES: { pace: Pace; name: string; sub: string }[] = [
  { pace: 'one', name: 'One beat at a time', sub: 'each beat waits for a tap' },
  { pace: 'all', name: 'All at once', sub: 'each beat shows as it is told; a page still turns on a tap' },
]

export function SettingsLeft({ data, actions }: PageArgs) {
  return (
    <Page side="l" view="settings" problems={data.problems}>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          Settings
        </h2>
      </Cartouche>
      <Placard className="set-run">
        <div className="lab">This run</div>
        <p className="read-s">Ends the road you are on, and you choose a new crew.</p>
      </Placard>
      <div className="set-act">
        <BeginAnew disabled={reading(data) || data.busy} onEnd={() => void actions.beginAnew()} />
      </div>
    </Page>
  )
}

export function SettingsRight() {
  const pace = usePace()
  const { toggle, picker } = usePicker()
  const name = PACES.find((one) => one.pace === pace)?.name ?? PACES[0].name
  return (
    <Page side="r" view="settings">
      <Placard className="set-pace">
        <div className="lab">Reading</div>
        <p className="read-s">How the teller tells an encounter</p>
      </Placard>
      <div className="set-act">
        <Pick
          cue="Change"
          label={`Reading: ${name}`}
          className="pace-pick"
          rot={-0.6}
          onOpen={(anchor) =>
            toggle(anchor, {
              title: 'Reading',
              options: PACES.map((one) => ({ key: one.pace, label: one.name, sub: one.sub, chosen: one.pace === pace })),
              onChoose: (index) => setPace(PACES[index].pace),
            })
          }
        >
          {name}
        </Pick>
      </div>
      {picker}
    </Page>
  )
}
