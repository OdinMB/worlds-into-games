// Begin a new run over an open one (the first-playable plan's question 20): a plain ticket that
// asks first, in a two-choice picker, whether to end this run; keeping on the road is the first
// choice and closes it. Waits, aria-disabled, while a threshold is told or the server answers.

import { Ticket } from '../book/controls'
import { usePicker } from '../book/usePicker'
import { words } from '../world/world'

export function BeginAnew({ disabled, onEnd }: { disabled: boolean; onEnd: () => void }) {
  const { toggle, picker } = usePicker()
  return (
    <>
      <Ticket
        disabled={disabled}
        onClick={(anchor) =>
          toggle(anchor, {
            title: 'End this run?',
            options: [
              { key: 'keep', label: words.keep_run },
              { key: 'end', label: 'End it and choose a new crew' },
            ],
            onChoose: (index) => {
              if (index === 1) onEnd()
            },
          })
        }
      >
        Begin a new run
      </Ticket>
      {picker}
    </>
  )
}
