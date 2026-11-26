// A watch job given through the page's picker, one choice at a time, as watchFlow.ts steps it:
// Choose who, then Which part for a Scout, or Whose wound and Paid with for a Tend. The last
// choice sends the job; Escape at any point closes the picker and sends nothing.

import type { JobKind, JobRequest, RunView } from '../api/types'
import { crewArt } from '../art'
import { campStatus, type Names } from '../book/names'
import { ItemPic } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import type { PickerSpec } from '../book/usePicker'
import { watchStep, withChoice, type WatchChoice, type WatchOption } from './watchFlow'

const TITLES: Record<WatchOption['choice'], string> = {
  who: 'Choose who',
  part: 'Which part',
  wound: 'Whose wound',
  paid: 'Paid with',
}

/** A member's portrait in a picker option, where they have one. */
export function crewPicture(member: string) {
  const src = Object.hasOwn(crewArt, member) ? crewArt[member] : undefined
  return src && <img className="ipic opic" src={src} alt="" />
}

function option(run: RunView, named: Names, choice: WatchOption): PickerOption {
  switch (choice.choice) {
    case 'who': {
      const member = run.crew.find((m) => m.member === choice.member)
      const trade = named.member(choice.member)?.old_trade
      const status = member ? campStatus(run, member).filter(Boolean).join(' · ') : ''
      return {
        key: choice.member,
        label: named.crew(choice.member),
        sub: [trade, status].filter(Boolean).join(' · '),
        picture: crewPicture(choice.member),
        disabled: choice.why !== null,
      }
    }
    case 'part':
      return { key: choice.part, label: choice.label }
    case 'wound':
      return {
        key: `${choice.patient}:${choice.wound}`,
        label: `${named.crew(choice.patient)}: ${choice.name}`,
        picture: crewPicture(choice.patient),
      }
    case 'paid':
      return {
        key: choice.item,
        label: named.item(choice.item),
        picture: <ItemPic item={choice.item} className="opic" />,
      }
  }
}

export interface WatchPicker {
  toggle: (anchor: HTMLElement, spec: PickerSpec) => void
  open: (anchor: HTMLElement, spec: PickerSpec) => void
}

/** Opens the job's next picker on `anchor` (the first toggles), or sends the finished job. */
export function giveJob(
  picker: WatchPicker,
  anchor: HTMLElement,
  run: RunView,
  named: Names,
  kind: JobKind,
  send: (request: JobRequest) => void,
  chosen: WatchChoice = {},
): void {
  const step = watchStep(run, kind, chosen)
  if ('request' in step) {
    send(step.request)
    return
  }
  const { choice, options } = step.picker
  const spec: PickerSpec = {
    title: TITLES[choice],
    options: options.map((o) => option(run, named, o)),
    onChoose: (index) =>
      giveJob(picker, anchor, run, named, kind, send, withChoice(chosen, options[index])),
  }
  if (Object.keys(chosen).length === 0) picker.toggle(anchor, spec)
  else picker.open(anchor, spec)
}
