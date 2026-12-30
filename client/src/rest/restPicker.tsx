// An action at the resting place taken through the page's picker, one choice at a time, as
// restFlow.ts steps it: Paid with for an action that costs an item (a spare, or a walker's carried
// item by its carrier), then Whose wound for a tend of one, or Learn which for a learn. The last
// choice sends the action; an action that needs no choice is sent at once; Escape at any point
// closes the picker and sends nothing.

import type { Catalogue, RestAction, RestActionRequest, RunView } from '../api/types'
import { player } from '../audio/player'
import type { Names } from '../book/names'
import type { PaymentOption } from '../items/holding'
import { CrewPic, ItemPic, Pic } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import type { PickerSpec } from '../book/usePicker'
import { kinds } from '../world/world'
import { restStep, withChoice, type RestChoice, type RestOption } from './restFlow'

const TITLES: Record<RestOption['choice'], string> = {
  paid: 'Paid with',
  wound: 'Whose wound',
  learned: 'Learn which',
}

/** A rite or custom to learn, as its option shows it: its name, its cut-out, and which it is. */
function pieceOption(catalogue: Catalogue, named: Names, piece: string): PickerOption {
  const kind = catalogue.rites.some((one) => one.id === piece) ? 'rite' : 'custom'
  return {
    key: piece,
    label: named.prep(piece) ?? piece,
    sub: kinds[kind].a,
    picture: <Pic of={{ kind, id: piece }} className="opic" />,
  }
}

/** Something that pays, as its option shows it: a spare by its item's picture, a carried item by
 * its carrier's, who gives it up. */
function paymentOption(named: Names, payment: PaymentOption): PickerOption {
  if (payment.kind === 'spare') {
    return {
      key: payment.item,
      label: named.item(payment.item),
      sub: 'from the spares',
      picture: <ItemPic item={payment.item} className="opic" />,
    }
  }
  return {
    key: `${payment.item}@${payment.carrier}`,
    label: named.item(payment.item),
    sub: `carried by ${named.crew(payment.carrier)}`,
    picture: <CrewPic member={payment.carrier} className="opic" />,
  }
}

function option(catalogue: Catalogue, named: Names, choice: RestOption): PickerOption {
  switch (choice.choice) {
    case 'paid':
      return paymentOption(named, choice.payment)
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
  const asked = Object.keys(chosen).length > 0
  if ('request' in step) {
    // a choice in the picker has sounded already
    if (!asked) player.play({ kind: 'choice' })
    send(step.request)
    return
  }
  const { choice, options } = step.picker
  const spec: PickerSpec = {
    title: TITLES[choice],
    options: options.map((one) => option(book.catalogue, book.named, one)),
    onChoose: (index) => chooseAndTake(picker, anchor, book, action, send, withChoice(chosen, options[index])),
  }
  if (asked) picker.open(anchor, spec)
  else picker.toggle(anchor, spec)
}

/** Whether pressing the action opens a picker before anything is sent. */
export function asksFirst(run: RunView, action: RestAction): boolean {
  return 'picker' in restStep(run, action, {})
}
