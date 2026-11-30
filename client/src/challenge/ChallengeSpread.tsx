// The Challenge spread, before a threshold, where everything before Set out is done, beside the
// Resting place spread while the crew stand at one. Left: the challenge on its stage under the
// arch, its opening, and what the crew know of it (challenge/WhatTheCrewKnow.tsx: what is at
// stake, signs, the threshold's conditions, rumours, parts turned face-up, clues heard at resting
// places), written out on a wide book and a chip that reads it on a narrower one. Right: the
// three slots of who steps forward (challenge/LoadoutCard.tsx: who, stance, item, a filled and an
// empty card standing the same height; the who-picker fades a member on another card, who moves
// if chosen, and flags who is wounded; the stance picker asks *Choose a stance* while the member
// has none; the Exchange picker says what the held item is), then the one rite and the one
// custom, of those the crew know, as two slots side by side (challenge/PrepCard.tsx; their pickers
// say what the chosen piece does), and Set out, the picture of the caravan setting off, which ends
// a stay at a resting place and, while it waits, says why (who to choose, whose stance is missing,
// who stayed behind, or that the threshold is being told). Its own styles: challenge/challenge.css.

import './challenge.css'

import type { Member, Piece } from '../api/types'
import { artOf, challengeArt, customArt, riteArt } from '../art'
import { Page } from '../book/Book'
import { SetOut } from '../book/controls'
import { forwardStatus, listed, names, type Names } from '../book/names'
import { Cartouche, CrewPic, Cut, Flags, ItemPic, Pic, Placard, Stage } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import { reading, type PageArgs } from '../book/spread'
import { usePicker, type PickerSpec } from '../book/usePicker'
import { heldItem } from '../items/holding'
import { EmptyCard, FilledCard, WHO_ELSE } from './LoadoutCard'
import { PrepCard } from './PrepCard'
import { WhatTheCrewKnow } from './WhatTheCrewKnow'
import {
  customChoices,
  itemChoices,
  riteChoices,
  setCustom,
  setOutBlock,
  setRite,
  setSlot,
  setStance,
  slotChoices,
  toggleCarry,
  toSetOutRequest,
  type ForwardSlot,
  type ItemChoice,
  type SetOutBlock,
} from './loadout'

export function ChallengeLeft({ data }: PageArgs) {
  const { challenge } = data.run.next
  const { toggle, picker } = usePicker()
  const plate = artOf(challengeArt, challenge.picture)

  return (
    <Page side="l" view="challenge">
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {challenge.name}
        </h2>
      </Cartouche>
      <Stage className="s-ch" mid>
        {plate && <Cut src={plate} className="tree cx" />}
      </Stage>
      <Placard className="ch-open">
        <p className="read dc">{challenge.opening}</p>
      </Placard>
      <WhatTheCrewKnow threshold={data.run.next} toggle={toggle} />
      {picker}
    </Page>
  )
}

function itemOption(named: Names, member: string, holding: string | null, choice: ItemChoice) {
  const held = holding === null ? null : named.item(holding)
  switch (choice.kind) {
    case 'carry':
      return {
        key: 'carry',
        label: 'Carries it',
        sub: held ?? undefined,
        chosen: choice.chosen,
        disabled: !choice.allowed,
      }
    case 'leave':
      return { key: 'leave', label: 'Leaves it at camp', chosen: choice.chosen }
    case 'spare':
      return {
        key: `spare:${choice.item}`,
        label: named.item(choice.item),
        sub: 'from the spares',
        picture: <ItemPic item={choice.item} className="opic" />,
      }
    case 'swap':
      return {
        key: `swap:${choice.item}`,
        label: named.item(choice.item),
        sub: `swap with ${named.crew(choice.holder)}`,
        picture: <ItemPic item={choice.item} className="opic" />,
      }
    case 'down':
      return { key: 'down', label: 'Put it down', sub: `${named.crew(member)} keeps no item` }
  }
}

/** Why Set out waits while a threshold is told. */
const STILL = 'Wait until this threshold is told'

/** Why Set out waits, in the book's words: who to choose, whose stance is missing, who stayed
 * behind. */
function blockWords(block: SetOutBlock, named: Names): string {
  switch (block.kind) {
    case 'no-one':
      return 'Choose who steps forward'
    case 'no-stance':
      return `Choose a stance for ${listed(block.members.map(named.crew))}`
    case 'stayed-behind':
      return `${listed(block.members.map(named.crew))} stayed behind`
  }
}

/** A rite's or a custom's picker: the title, the chosen piece's words under it (which the slot's
 * tip shows on hover, for a tap; ADR-0039), the pieces with their cut-outs, then none. */
function prepPicker({
  title,
  pieces,
  art,
  none,
  current,
  choose,
}: {
  title: string
  pieces: Piece[]
  art: Readonly<Record<string, string>>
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
      picture: id === null ? undefined : <Pic src={artOf(art, id)} className="opic" />,
      chosen: (current?.id ?? null) === id,
    })),
    onChoose: (i) => choose(ids[i]),
  }
}

export function ChallengeRight({ data, actions }: PageArgs) {
  const { run, catalogue, form, busy } = data
  const named = names(catalogue)
  const { toggle, picker } = usePicker()
  const still = reading(data)
  const opens = (open: (anchor: HTMLElement) => void) => (still ? null : open)
  const change = actions.changeLoadout
  const member = (id: string): Member | undefined => run.crew.find((m) => m.member === id)
  const anyone = form.forward.some((slot) => slot !== null)
  const block = setOutBlock(form, run.crew)

  function chooseWho(index: number, anchor: HTMLElement) {
    const choices = slotChoices(run, form, index)
    toggle(anchor, {
      title: 'Choose who',
      options: choices.map((choice): PickerOption => {
        if (choice.member === null) return { key: 'no one', label: 'No one', chosen: choice.chosen }
        const m = member(choice.member)
        return {
          key: choice.member,
          label: named.crew(choice.member),
          sub: [
            named.member(choice.member)?.old_trade,
            m && forwardStatus(m),
            choice.elsewhere ? 'on another card' : null,
          ]
            .filter(Boolean)
            .join(' · '),
          picture: <CrewPic member={choice.member} className="opic" />,
          marks: choice.flags.length > 0 ? <Flags flags={choice.flags} /> : undefined,
          chosen: choice.chosen,
          // Still choosable: choosing a member on another card moves them here (`setSlot` swaps).
          subdued: choice.elsewhere,
        }
      }),
      onChoose: (i) => change(setSlot(form, run.crew, index, choices[i].member)),
    })
  }

  function chooseStance(slot: ForwardSlot, anchor: HTMLElement) {
    toggle(anchor, {
      title: slot.stance === null ? 'Choose a stance' : 'Change stance',
      options: catalogue.stances.map((stance) => ({
        key: stance.id,
        label: stance.name,
        sub: stance.description,
        chosen: slot.stance === stance.id,
      })),
      onChoose: (i) => change(setStance(form, slot.member, catalogue.stances[i].id)),
    })
  }

  function chooseItem(slot: ForwardSlot, anchor: HTMLElement) {
    const holding = member(slot.member)?.item ?? null
    const choices = itemChoices(run, form, slot.member)
    toggle(anchor, {
      title: 'Exchange',
      // the held item's description, which the chip's tip shows on hover, for a tap (ADR-0039)
      about: heldItem(catalogue, member(slot.member))?.description,
      options: choices.map((choice) => itemOption(named, slot.member, holding, choice)),
      onChoose: (i) => {
        const choice = choices[i]
        if (choice.kind === 'carry' || choice.kind === 'leave') {
          if (!choice.chosen) change(toggleCarry(form, run.crew, slot.member))
        } else {
          void actions.exchange(slot.member, choice.item)
        }
      },
    })
  }

  const rite = catalogue.rites.find((piece) => piece.id === form.rite)
  const custom = catalogue.customs.find((piece) => piece.id === form.custom)

  const chooseRite = (anchor: HTMLElement) =>
    toggle(
      anchor,
      prepPicker({
        title: 'Change rite',
        pieces: riteChoices(run, catalogue),
        art: riteArt,
        none: 'No rite',
        current: rite,
        choose: (id) => change(setRite(form, id)),
      }),
    )

  const chooseCustom = (anchor: HTMLElement) =>
    toggle(
      anchor,
      prepPicker({
        title: 'Change custom',
        pieces: customChoices(run, catalogue),
        art: customArt,
        none: 'No custom',
        current: custom,
        choose: (id) => change(setCustom(form, id)),
      }),
    )

  const cards = form.forward.map((slot, i) => {
    if (slot === null) {
      return (
        <EmptyCard
          key={i}
          index={i}
          ask={anyone ? WHO_ELSE : 'Who steps forward?'}
          busy={busy}
          onWho={opens((anchor) => chooseWho(i, anchor))}
        />
      )
    }
    return (
      <FilledCard
        key={i}
        index={i}
        slot={slot}
        data={data}
        toggle={toggle}
        onWho={opens((anchor) => chooseWho(i, anchor))}
        onStance={opens((anchor) => chooseStance(slot, anchor))}
        onItem={itemChoices(run, form, slot.member).length > 0 ? opens((anchor) => chooseItem(slot, anchor)) : null}
      />
    )
  })

  return (
    <Page
      side="r"
      view="challenge"
      problems={data.problems}
      foot={
        <SetOut
          disabled={busy || still || block !== null}
          why={busy ? null : still ? STILL : block && blockWords(block, named)}
          onClick={() => void actions.setOut(toSetOutRequest(form))}
        >
          Set out
        </SetOut>
      }
    >
      <div className="crew-row">{cards}</div>
      <div className="prep-row">
        <PrepCard
          label="Rite"
          piece={rite}
          art={riteArt}
          cue="Change rite"
          ask="Add a rite"
          rot={-0.7}
          busy={busy}
          onOpen={opens(chooseRite)}
        />
        <PrepCard
          label="Custom"
          piece={custom}
          art={customArt}
          cue="Change custom"
          ask="Add a custom"
          rot={0.6}
          busy={busy}
          onOpen={opens(chooseCustom)}
        />
      </div>
      {picker}
    </Page>
  )
}
