// The Settings spread, under the gear tab, last on the road: today the one setting is the run
// itself. Left: the Settings cartouche, a placard on this run with its one line, and the ticket that
// begins a new run over it, which asks first (settings/BeginAnew.tsx); a refusal shows on the slip
// at its foot. Right: bare paper, until there is a second setting. It opens during a telling too,
// where the ticket waits. Its own styles: settings/settings.css.

import './settings.css'

import { Page } from '../book/Book'
import { Cartouche, Placard } from '../book/paper'
import { reading, type PageArgs } from '../book/spread'
import { BeginAnew } from './BeginAnew'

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
  return (
    <Page side="r" view="settings">
      {null}
    </Page>
  )
}
