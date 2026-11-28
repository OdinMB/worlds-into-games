// The Challenge spread, the night before a threshold, where everything before Set out is done.
// Left: the challenge on its stage under the arch, its opening, the chip that opens what the crew
// know of it (what is at stake, signs, the threshold's conditions, rumours, clues heard, parts
// turned face-up) in a reading popover, and the night's actions (camp/NightActions.tsx): the
// watch, Learn more and Tend, asking what they remember. Right: the three slots of who steps
// forward (who, stance, item), the rite, the two customs, the chosen rite's and customs' words
// (on a book wider than 1100px), and Set out.

import type { Member, Piece, ThresholdView } from '../api/types'
import { artOf, challengeArt, crewArt, customArt, riteArt } from '../art'
import { ArticleWhole, type Entry } from '../book/Article'
import { Page } from '../book/Book'
import { Pick, ReadingChip, SetOut } from '../book/controls'
import { forwardStatus, names, shapeOf, type Names } from '../book/names'
import { Cartouche, Cut, FigBox, ItemPic, Pic, Placard, Stage } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import { reading, type PageArgs } from '../book/spread'
import { usePicker } from '../book/usePicker'
import { NightActions, Watch } from '../camp/NightActions'
import { crewPicture } from '../camp/watchPicker'
import {
  canSetOut,
  customChoices,
  itemChoices,
  setCustom,
  setRite,
  setSlot,
  setStance,
  slotChoices,
  toggleCarry,
  toSetOutRequest,
  type ForwardSlot,
  type ItemChoice,
} from './loadout'
import { knownCount } from './known'

const KNOWN = 'What the crew know'

/** What the crew know of the threshold ahead, read in its popover: the stakes, its signs, the
 * hour and weather it is crossed in, rumours heard, clues remembered, parts turned face-up. */
function Known({ threshold, named }: { threshold: ThresholdView; named: Names }) {
  const { challenge } = threshold
  return (
    <>
      <div className="pk-h">
        <span className="lab">{KNOWN}</span>
      </div>
      <ul className="known">
        <li>
          <em>{challenge.stakes}</em>
        </li>
        {challenge.signs.map((sign) => (
          <li key={sign}>{sign}</li>
        ))}
        {threshold.conditions.map((condition) => (
          <li key={condition.id}>
            <span className="lab">{condition.name}:</span> {condition.description}
          </li>
        ))}
        {threshold.rumours.map((rumour) => (
          <li key={rumour}>
            <span className="lab">Rumour:</span> <em>{rumour}</em>
          </li>
        ))}
        {threshold.clues.map((clue) => (
          <li key={clue.wording}>
            <span className="lab">{named.crew(clue.member)} remembers:</span>{' '}
            <em>“{clue.wording}”</em>
          </li>
        ))}
        {threshold.face_up.map((part) => (
          <li key={part.slot}>
            <span className="lab">{part.label}:</span> {part.facts}
          </li>
        ))}
      </ul>
    </>
  )
}

export function ChallengeLeft({ data, actions }: PageArgs) {
  const { run, catalogue } = data
  const threshold = run.next
  const { challenge } = threshold
  const named = names(catalogue)
  const { toggle, open, picker } = usePicker()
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
      <div className="act-row">
        <ReadingChip
          title={KNOWN}
          line={knownCount(threshold)}
          rot={0.9}
          onOpen={(anchor) =>
            toggle(anchor, { label: KNOWN, body: <Known threshold={threshold} named={named} /> })
          }
        />
        <Watch night={run.night} />
      </div>
      <NightActions data={data} actions={actions} picker={{ toggle, open }} />
      {picker}
    </Page>
  )
}

const CARD_ROT = [-1.1, 0.8, -0.6]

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

/** The chosen rite and customs, each whole with its picture, name and words, under the loadout;
 * nothing for an empty slot. A book 1100px wide or narrower has no room for them (book.css): it
 * reads them on the Rites & Customs spread. */
function ChosenPrep({ rite, customs }: { rite: Piece | undefined; customs: Piece[] }) {
  const entry = (piece: Piece, art: Readonly<Record<string, string>>): Entry => ({
    id: piece.id,
    picture: artOf(art, piece.id),
    name: piece.name,
    words: piece.description,
  })
  const chosen = [
    ...(rite === undefined ? [] : [entry(rite, riteArt)]),
    ...customs.map((custom) => entry(custom, customArt)),
  ]
  if (chosen.length === 0) return null
  return (
    <div className="chosen whole-only">
      {chosen.map((one) => (
        <ArticleWhole key={one.id} entry={one} />
      ))}
    </div>
  )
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
          sub: [named.member(choice.member)?.old_trade, m && forwardStatus(run, m)]
            .filter(Boolean)
            .join(' · '),
          picture: crewPicture(choice.member),
          chosen: choice.chosen,
        }
      }),
      onChoose: (i) => change(setSlot(form, run.crew, index, choices[i].member)),
    })
  }

  function chooseStance(slot: ForwardSlot, anchor: HTMLElement) {
    toggle(anchor, {
      title: 'Change stance',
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

  function chooseRite(anchor: HTMLElement) {
    const rites = [...catalogue.rites.map((rite) => rite.id), null]
    toggle(anchor, {
      title: 'Change rite',
      options: rites.map((rite) => ({
        key: rite ?? 'no rite',
        label: rite === null ? 'No rite' : named.rite(rite),
        picture: rite === null ? undefined : <Pic src={artOf(riteArt, rite)} className="opic" />,
        chosen: form.rite === rite,
      })),
      onChoose: (i) => change(setRite(form, rites[i])),
    })
  }

  function chooseCustom(index: number, anchor: HTMLElement) {
    const choices = customChoices(
      catalogue.customs.map((custom) => custom.id),
      form,
      index,
    )
    toggle(anchor, {
      title: 'Change custom',
      options: choices.map((choice) => ({
        key: choice.custom ?? 'no custom',
        label: choice.custom === null ? 'No custom' : named.custom(choice.custom),
        picture:
          choice.custom === null ? undefined : (
            <Pic src={artOf(customArt, choice.custom)} className="opic" />
          ),
        chosen: choice.chosen,
      })),
      onChoose: (i) => change(setCustom(form, index, choices[i].custom)),
    })
  }

  const cards = form.forward.map((slot, i) => {
    const rot = { '--rot': `${CARD_ROT[i]}deg` }
    if (slot === null) {
      const ask = anyone ? 'Who else steps forward?' : 'Who steps forward?'
      return (
        <div key={i} className="card empty" style={rot}>
          <Pick
            cue="Choose who"
            label={ask}
            className="who"
            busy={busy}
            before={
              <span className="fig-box">
                <span className="hole">
                  <i />
                  <i />
                  <i />
                </span>
              </span>
            }
            onOpen={opens((anchor) => chooseWho(i, anchor))}
          >
            <span className="empty-t">{ask}</span>
          </Pick>
        </div>
      )
    }
    const m = member(slot.member)
    const holding = m?.item ?? null
    const stance = slot.stance === null ? null : named.stance(slot.stance)
    return (
      <div key={i} className="card" style={rot}>
        <Pick
          cue="Choose who"
          label={named.crew(slot.member)}
          className="who"
          busy={busy}
          before={
            <FigBox
              src={crewArt[slot.member]}
              alt=""
              shape={m ? shapeOf(run, m) : 'fresh'}
            />
          }
          onOpen={opens((anchor) => chooseWho(i, anchor))}
        >
          <span className="nm">{named.crew(slot.member)}</span>
          <span className="ln">{named.member(slot.member)?.old_trade}</span>
        </Pick>
        <Pick
          cue="Change stance"
          label={stance ?? 'no stance'}
          className="stance"
          rot={i % 2 ? 0.8 : -0.8}
          busy={busy}
          onOpen={opens((anchor) => chooseStance(slot, anchor))}
        >
          {stance ?? (
            <span className="empty-t" aria-hidden="true">
              · · ·
            </span>
          )}
        </Pick>
        <Pick
          cue="Exchange"
          label={
            holding === null
              ? 'no item'
              : `${named.item(holding)}${slot.carriesItem ? '' : ', left at camp'}`
          }
          className="item"
          rot={i % 2 ? -0.6 : 0.7}
          busy={busy}
          onOpen={
            itemChoices(run, form, slot.member).length > 0
              ? opens((anchor) => chooseItem(slot, anchor))
              : null
          }
        >
          {holding === null ? (
            <span className="empty-t">no item</span>
          ) : (
            <>
              <ItemPic item={holding} className={slot.carriesItem ? '' : 'left'} />
              <span className="in">
                {slot.carriesItem ? named.item(holding) : <span className="empty-t">left at camp</span>}
              </span>
            </>
          )}
        </Pick>
      </div>
    )
  })

  const rite = form.rite === null ? null : named.rite(form.rite)
  return (
    <Page
      side="r"
      view="challenge"
      problems={data.problems}
      foot={
        <SetOut
          disabled={busy || still || !canSetOut(form, run.crew)}
          onClick={() => void actions.setOut(toSetOutRequest(form))}
        >
          Set out
        </SetOut>
      }
    >
      <div className="lab sec">Stepping forward</div>
      <div className="crew-row">{cards}</div>
      <div className="prep-row">
        <div>
          <div className="lab sec">Before the threshold</div>
          <Pick
            cue="Change rite"
            label={rite ?? 'No rite'}
            className="rite"
            rot={-1}
            busy={busy}
            onOpen={opens(chooseRite)}
          >
            {rite ?? <span className="empty-t">No rite</span>}
          </Pick>
        </div>
        <div>
          <div className="lab sec">Customs</div>
          <div className="cust-pair">
            {form.customs.map((custom, i) => (
              <Pick
                key={i}
                cue="Change custom"
                label={custom === null ? 'Add a custom' : named.custom(custom)}
                className="custom"
                rot={i ? 0.9 : -0.7}
                busy={busy}
                onOpen={opens((anchor) => chooseCustom(i, anchor))}
              >
                {custom === null ? (
                  <span className="empty-t">Add a custom</span>
                ) : (
                  named.custom(custom)
                )}
              </Pick>
            ))}
          </div>
        </div>
      </div>
      <ChosenPrep
        rite={catalogue.rites.find((piece) => piece.id === form.rite)}
        customs={form.customs.flatMap((id) => catalogue.customs.filter((piece) => piece.id === id))}
      />
      {picker}
    </Page>
  )
}
