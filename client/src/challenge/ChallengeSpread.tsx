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
// who stayed behind, or that the threshold is being told). The pickers are built in
// challenge/pickers.tsx; this page lays them out. Its own styles: challenge/challenge.css.

import './challenge.css'

import { artOf, challengeArt, customArt, riteArt } from '../art'
import { Page } from '../book/Book'
import { SetOut } from '../book/controls'
import { listed, names, type Names } from '../book/names'
import { Cartouche, Cut, Placard, Stage } from '../book/paper'
import { reading, type PageArgs } from '../book/spread'
import { usePicker } from '../book/usePicker'
import { EmptyCard, FilledCard, WHO_ELSE } from './LoadoutCard'
import { PrepCard } from './PrepCard'
import { WhatTheCrewKnow } from './WhatTheCrewKnow'
import {
  customChoices,
  riteChoices,
  setCustom,
  setOutBlock,
  setRite,
  toSetOutRequest,
  type SetOutBlock,
} from './loadout'
import { hasItemChoices, itemPicker, prepPicker, stancePicker, whoPicker, type LoadoutBook } from './pickers'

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

/** Focus on the who chip of card `index` in the row, where focus has nowhere else to be: still on
 * the chip that asked (now gone) or fallen to the page. */
function focusWho(row: Element, index: number) {
  const active = document.activeElement
  if (active !== null && active !== document.body && active.isConnected) return
  row.children[index]?.querySelector<HTMLElement>('button.who')?.focus({ preventScroll: true })
}

export function ChallengeRight({ data, actions }: PageArgs) {
  const { run, catalogue, form, busy } = data
  const named = names(catalogue)
  const { toggle, picker } = usePicker()
  const still = reading(data)
  const opens = (open: (anchor: HTMLElement) => void) => (still ? null : open)
  const change = actions.changeLoadout
  const anyone = form.forward.some((slot) => slot !== null)
  const block = setOutBlock(form, run.crew)
  const book: LoadoutBook = {
    run,
    catalogue,
    named,
    form,
    change,
    exchange: (member, item) => void actions.exchange(member, item),
  }
  const chooseWho = (index: number, anchor: HTMLElement) => {
    const spec = whoPicker(book, index)
    const empty = form.forward[index] === null
    toggle(anchor, {
      ...spec,
      onChoose: (i) => {
        spec.onChoose(i)
        // A card filled from empty is drawn anew, its who chip a new button: once it is drawn,
        // focus follows to it rather than falling to the page.
        const row = anchor.closest('.crew-row')
        if (empty && row !== null) requestAnimationFrame(() => focusWho(row, index))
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
        onStance={opens((anchor) => toggle(anchor, stancePicker(book, slot)))}
        onItem={hasItemChoices(book, slot) ? opens((anchor) => toggle(anchor, itemPicker(book, slot))) : null}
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
          busy={busy}
          why={still ? STILL : block && blockWords(block, named)}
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
