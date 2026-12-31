// The Challenge right page's pickers, built from the loadout's rules (challenge/loadout.ts) for the
// page to open on the chip that asked: who steps forward into a slot (each walking member with
// their old trade, standing, a wound's icon and their gifts, a member on another card faded but still
// choosable, then no one), a member's stance (or no particular one), what a
// member does with their item (carry it, leave it behind, then the exchanges, items/holding.ts),
// and a rite or a custom of those the crew know. A member who steps forward has a sound of their own.
// ChallengeRight lays out the page and wires these.

import type { Catalogue, Member, Piece, RunView } from '../api/types'
import { player } from '../audio/player'
import { flagsOf, forwardStatus, type Names } from '../book/names'
import { CrewPic, Flags, ItemPic, Pic } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import type { PickerSpec } from '../book/usePicker'
import { exchangeOption, heldItem } from '../items/holding'
import { prepRef } from '../world/pictures'
import { words } from '../world/world'
import {
  itemChoices,
  setSlot,
  setStance,
  slotChoices,
  startingStance,
  toggleCarry,
  type ForwardSlot,
  type ItemChoice,
  type LoadoutForm,
} from './loadout'
import { OptionGifts } from './OptionGifts'

/** What the pickers read and change: the run and its catalogue, the form, and the page's ways to
 * change the form and to exchange. */
export interface LoadoutBook {
  run: RunView
  catalogue: Catalogue
  named: Names
  form: LoadoutForm
  change: (form: LoadoutForm) => void
  exchange: (member: string, item: string | null) => void
}

function memberOf(run: RunView, id: string): Member | undefined {
  return run.crew.find((m) => m.member === id)
}

/** Who may step forward into slot `index`. */
export function whoPicker(book: LoadoutBook, index: number): PickerSpec {
  const { run, catalogue, form, named, change } = book
  const choices = slotChoices(run, form, index)
  return {
    title: 'Choose who',
    options: choices.map((choice): PickerOption => {
      if (choice.member === null) return { key: 'no one', label: 'No one', chosen: choice.chosen }
      const m = memberOf(run, choice.member)
      const flags = m ? flagsOf(m) : []
      return {
        key: choice.member,
        label: named.crew(choice.member),
        sub: [named.member(choice.member)?.old_trade, m && forwardStatus(m), choice.elsewhere ? 'on another card' : null]
          .filter(Boolean)
          .join(' · '),
        picture: <CrewPic member={choice.member} className="opic" />,
        marks: flags.length > 0 ? <Flags flags={flags} /> : undefined,
        brings: <OptionGifts traits={named.member(choice.member)?.traits ?? []} />,
        chosen: choice.chosen,
        // Still choosable: choosing a member on another card moves them here (`setSlot` swaps).
        subdued: choice.elsewhere,
      }
    }),
    onChoose: (i) => {
      const { member, chosen } = choices[i]
      if (member !== null && !chosen) player.play({ kind: 'crew', member })
      change(setSlot(form, run.crew, index, member, startingStance(catalogue, index)))
    },
  }
}

/** The stances for the member in `slot`, then no particular one. */
export function stancePicker(book: LoadoutBook, slot: ForwardSlot): PickerSpec {
  const { catalogue, form, change } = book
  const ids = [...catalogue.stances.map((stance) => stance.id), null]
  return {
    title: slot.stance === null ? 'Choose a stance' : 'Change stance',
    options: ids.map((id, i) => ({
      key: id ?? 'none',
      label: id === null ? 'No particular one' : catalogue.stances[i].name,
      sub: id === null ? 'their gifts and what they carry lead them' : catalogue.stances[i].description,
      chosen: slot.stance === id,
    })),
    onChoose: (i) => change(setStance(form, slot.member, ids[i])),
  }
}

function itemOption(named: Names, member: string, holding: string | null, choice: ItemChoice): PickerOption {
  switch (choice.kind) {
    case 'carry':
      return {
        key: 'carry',
        label: 'Carries it',
        sub: holding === null ? undefined : named.item(holding),
        chosen: choice.chosen,
        disabled: !choice.allowed,
      }
    case 'leave':
      return { key: 'leave', label: words.leaves_behind, chosen: choice.chosen }
    default: {
      const { item, ...option } = exchangeOption(choice, named, `${named.crew(member)} keeps no item`)
      return { ...option, picture: item === null ? undefined : <ItemPic item={item} className="opic" /> }
    }
  }
}

/** Whether the member in `slot` has anything to do with an item: the card's chip opens nothing
 * where not. */
export function hasItemChoices(book: LoadoutBook, slot: ForwardSlot): boolean {
  return itemChoices(book.run, book.form, slot.member).length > 0
}

/** What the member in `slot` may do with their item: carry it or leave it, then the exchanges. */
export function itemPicker(book: LoadoutBook, slot: ForwardSlot): PickerSpec {
  const { run, catalogue, named, form, change, exchange } = book
  const holder = memberOf(run, slot.member)
  const holding = holder?.item ?? null
  const choices = itemChoices(run, form, slot.member)
  return {
    title: 'Exchange',
    // the held item's description, which the chip's tip shows on hover, for a tap (ADR-0039)
    about: heldItem(catalogue, holder)?.description,
    options: choices.map((choice) => itemOption(named, slot.member, holding, choice)),
    onChoose: (i) => {
      const choice = choices[i]
      if (choice.kind === 'carry' || choice.kind === 'leave') {
        if (!choice.chosen) change(toggleCarry(form, run.crew, slot.member))
      } else {
        exchange(slot.member, choice.item)
      }
    },
  }
}

/** A rite's or a custom's picker: the title, the chosen piece's words under it (which the slot's
 * tip shows on hover, for a tap; ADR-0039), the pieces with their cut-outs, then none. */
export function prepPicker({
  title,
  pieces,
  none,
  current,
  choose,
}: {
  title: string
  pieces: Piece[]
  /** The option for none: *No rite*, *No custom*. */
  none: string
  current: Piece | undefined
  choose: (id: string | null) => void
}): PickerSpec {
  const ids = [...pieces.map((piece) => piece.id), null]
  return {
    title,
    about: current?.description,
    options: ids.map((id, i) => ({
      key: id ?? none,
      label: id === null ? none : pieces[i].name,
      picture: id === null ? undefined : <Pic of={prepRef(id)} className="opic" />,
      chosen: (current?.id ?? null) === id,
    })),
    onChoose: (i) => choose(ids[i]),
  }
}
