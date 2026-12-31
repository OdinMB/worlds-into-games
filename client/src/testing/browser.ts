// What jsdom lacks for the whole book to be read in it: leaves that turn, columns and beats with a
// height, and a telling's stream, which the test sends itself.

import { vi } from 'vitest'

import type { TellingEvent } from '../api/types'

/** A telling's stream, with the test as the server. */
export class ScriptedSource extends EventTarget {
  static readonly CONNECTING = 0
  static readonly OPEN = 1
  static readonly CLOSED = 2
  /** Every stream asked for, in order. */
  static opened: ScriptedSource[] = []

  readonly url: string
  readyState: number = ScriptedSource.OPEN
  onerror: (() => void) | null = null
  #sent = 0

  constructor(url: string) {
    super()
    this.url = url
    ScriptedSource.opened.push(this)
  }

  close(): void {
    this.readyState = ScriptedSource.CLOSED
  }

  /** Sends the telling's next event, numbered as the server does. */
  send({ name, data }: TellingEvent): void {
    this.#sent += 1
    this.dispatchEvent(new MessageEvent(name, { data: JSON.stringify(data), lastEventId: String(this.#sent) }))
  }
}

/** Room for one beat in each column, so that a step of more than two goes on over a further leaf. */
const LAYOUT = '.beats{ height:200px; padding:0; } .beat{ height:120px; }'

/** Gives jsdom these, until the returned function is called. */
export function standInBrowser(): () => void {
  ScriptedSource.opened = []
  vi.stubGlobal('EventSource', ScriptedSource)
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    },
  )
  Element.prototype.animate = () => ({ finished: Promise.resolve(), cancel() {} }) as unknown as Animation
  const layout = document.createElement('style')
  layout.textContent = LAYOUT
  document.head.append(layout)
  return () => {
    vi.unstubAllGlobals()
    Reflect.deleteProperty(Element.prototype, 'animate')
    layout.remove()
  }
}
