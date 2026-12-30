// What stands in the book's place when a page of it cannot be drawn, where React would leave the screen
// blank: a plain placard on the bare desk (main.tsx puts it around everything). A reload may put it right,
// and keeps the run this browser remembers. Where that run is itself what cannot be drawn, every reload
// ends here again, so the player may leave it: only then is it forgotten, and only the run that was
// remembered as the book broke, not one a second tab has begun since. The server keeps it until its time
// runs out, as any run nobody comes back to. The words are the book's own, the same in every world.

import './bookBoundary.css'

import { Component, useState, type ReactNode } from 'react'

import { forgetRun, ownRun } from '../api/ownRun'
import { player } from '../audio/player'
import { Ticket } from './controls'
import { Placard } from './paper'

interface Props {
  children: ReactNode
  /** Loads the page again; a test gives its own. */
  reload?: () => void
}

export class BookBoundary extends Component<Props, { broken: boolean }> {
  state = { broken: false }

  static getDerivedStateFromError() {
    return { broken: true }
  }

  componentDidCatch() {
    player.stop()
  }

  render() {
    const { children, reload = () => window.location.reload() } = this.props
    return this.state.broken ? <BrokenBook reload={() => reopen(reload)} /> : children
  }
}

/** Reloads without the address's hash, so that the book opens where the run stands: with it, one spread that
 * cannot be drawn would open again each time and pass for a run that cannot. */
function reopen(reload: () => void) {
  window.history.replaceState(null, '', window.location.pathname + window.location.search)
  reload()
}

function BrokenBook({ reload }: { reload: () => void }) {
  const [run] = useState(() => ownRun())
  return (
    <div className="wrap broken" role="alert">
      <Placard backed dk="pc" rot={-0.8}>
        <h2 className="title">This page would not open</h2>
        {run === null ? (
          <p>Something in the book went wrong. Reload the page to open it again.</p>
        ) : (
          <>
            <p>Something in the book went wrong. Your run is still kept: reload the page to go on with it.</p>
            <p>If this page comes back, you can leave the run and begin a new one. You cannot return to it then.</p>
          </>
        )}
      </Placard>
      <div className="broken-foot">
        <Ticket onClick={reload}>Reload the page</Ticket>
        {run !== null && (
          <Ticket
            onClick={() => {
              forgetRun(run)
              reload()
            }}
          >
            Begin a new run
          </Ticket>
        )}
      </div>
    </div>
  )
}
