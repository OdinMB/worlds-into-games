// An action at the resting place taken through the page's picker, one choice at a time, as
// restFlow.ts steps it: Paid with for an action that costs a spare, then Whose wound for a tend of
// one, or Learn which for a learn. The last choice sends the action; an action that needs no
// choice is sent at once; Escape at any point closes the picker and sends nothing.

import type { Catalogue, RestAction, RestActionRequest, RunView } from '../api/types'
import { prepArt } from '../art'
import type { Names } from '../book/names'
import { CrewPic, ItemPic, Pic } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import type { PickerSpec } from '../book/usePicker'
import { restStep, withChoice, type RestChoice, type RestOption } from './restFlow'

const TITLES: Record<RestOption['choice'], string> = {
  paid: 'Paid with',
  wound: 'Whose wound',
  learned: 'Learn which',
}

/** A rite or custom to learn, as its option shows it: its name, its cut-out, and which it is. */
function pieceOption(catalogue: Catalogue, named: Names, piece: string): PickerOption {
  const rite = catalogue.rites.some((one) => one.id === piece)
  return {
    key: piece,
    label: named.prep(piece) ?? piece,
    sub: rite ? 'a rite' : 'a custom',
    picture: <Pic src={prepArt(piece)} className="opic" />,
  }
}

function option(catalogue: Catalogue, named: Names, choice: RestOption): PickerOption {
  switch (choice.choice) {
    case 'paid':
      return {
        key: choice.item,
        label: named.item(choice.item),
        picture: <ItemPic item={choice.item} className="opic" />,
      }
    case 'wound':
      return {
        key: `${choice.patient}:${choice.wound}`,
        label: `${named.crew(choice.patient)}: ${choice.name}`,
        picture: <CrewPic member={choice.patient} className="opic" />,
      }
    case 'learned':
      return pieceOption(catalogue, named, choice.piece)
  }
}

export interface RestPicker {
  toggle: (anchor: HTMLElement, spec: PickerSpec) => void
  open: (anchor: HTMLElement, spec: PickerSpec) => void
}

/** What the steps read: the run, and the catalogue and its names. */
export interface RestBook {
  run: RunView
  catalogue: Catalogue
  named: Names
}

/** Opens the action's next picker on `anchor` (the first toggles), or sends the finished action. */
export function chooseAndTake(
  picker: RestPicker,
  anchor: HTMLElement,
  book: RestBook,
  action: RestAction,
  send: (request: RestActionRequest) => void,
  chosen: RestChoice = {},
): void {
  const step = restStep(book.run, action, chosen)
  if ('request' in step) {
    send(step.request)
    return
  }
  const { choice, options } = step.picker
  const spec: PickerSpec = {
    title: TITLES[choice],
    options: options.map((one) => option(book.catalogue, book.named, one)),
    onChoose: (index) => chooseAndTake(picker, anchor, book, action, send, withChoice(chosen, options[index])),
  }
  if (Object.keys(chosen).length === 0) picker.toggle(anchor, spec)
  else picker.open(anchor, spec)
}

/** Whether pressing the action opens a picker before anything is sent. */
export function asksFirst(run: RunView, action: RestAction): boolean {
  return 'picker' in restStep(run, action, {})
}
