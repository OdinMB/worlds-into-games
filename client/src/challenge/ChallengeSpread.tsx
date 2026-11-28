// The Challenge spread, the night before a threshold, where everything before Set out is done.
// Left: the challenge on its stage under the arch, its opening, the chip that opens what the crew
// know of it (what is at stake, signs, the threshold's conditions, rumours, clues heard, parts
// turned face-up) in a reading popover, and the night's actions (camp/NightActions.tsx): the
// watch, Learn more and Tend, asking what they remember. Right: the three slots of who steps
// forward (who, stance, item; over a member's figure the icons of a job tonight and a wound, and
// their gifts' pictures, each opening the gift in a reading; the who-picker fades a member on
// another card, who moves if chosen, and flags who works a job tonight or is wounded), the one
// rite, the one custom, the chosen rite's and custom's words (on a book wider than 1100px), and
// Set out, the picture of the caravan setting off.

import type { Member, Piece, ThresholdView } from '../api/types'
import { artOf, challengeArt, crewArt, customArt, riteArt, traitArt } from '../art'
import { ArticleWhole, type Entry } from '../book/Article'
import { Page } from '../book/Book'
import { GiftBadge, Pick, ReadingChip, SetOut } from '../book/controls'
import { flagsOf, flagWords, forwardStatus, names, type Names } from '../book/names'
import { Cartouche, Cut, FigBox, Flags, ItemPic, Pic, Placard, Stage } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import { reading, type PageArgs } from '../book/spread'
import { usePicker, type PickerSpec, type Toggle } from '../book/usePicker'
import { NightActions, Watch } from '../camp/NightActions'
import { crewPicture } from '../camp/watchPicker'
import { EntryReading } from '../crew/EntryReading'
import { giftEntry } from '../crew/marks'
import {
  canSetOut,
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

/** A rite's or a custom's picker: the title, the pieces with their cut-outs, then none. */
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
  current: string | null
  choose: (id: string | null) => void
}): PickerSpec {
  const ids = [...pieces.map((piece) => piece.id), null]
  return {
    title,
    options: ids.map((id, i) => ({
      key: id ?? none,
      label: id === null ? none : pieces[i].name,
      picture: id === null ? undefined : <Pic src={artOf(art, id)} className="opic" />,
      chosen: current === id,
    })),
    onChoose: (i) => choose(ids[i]),
  }
}

type Open = ((anchor: HTMLElement) => void) | null

/** A filled loadout card: the member's figure as the *Choose who* chip (named with their flags'
 * words), over it the icons of a job tonight and a wound (top left) and the pictures of their
 * gifts that have one (top right, each opening the gift in a reading), then the stance and the
 * item. Each `on*` opens its picker, or is null where it opens nothing (while a threshold is told,
 * or no item choices). */
function FilledCard({
  index,
  slot,
  data,
  toggle,
  onWho,
  onStance,
  onItem,
}: {
  index: number
  slot: ForwardSlot
  data: PageArgs['data']
  toggle: Toggle
  onWho: Open
  onStance: Open
  onItem: Open
}) {
  const { run, catalogue, busy } = data
  const named = names(catalogue)
  const m = run.crew.find((one) => one.member === slot.member)
  const name = named.crew(slot.member)
  const holding = m?.item ?? null
  const stance = slot.stance === null ? null : named.stance(slot.stance)
  const flags = m ? flagsOf(run, m) : []
  const flagged = flagWords(flags)
  const gifts = (named.member(slot.member)?.traits ?? []).filter((trait) => artOf(traitArt, trait.id) !== undefined)
  return (
    <div className="card" style={{ '--rot': `${CARD_ROT[index]}deg` }}>
      <Pick
        cue="Choose who"
        label={flagged ? `${name}, ${flagged}` : name}
        className="who"
        busy={busy}
        before={<FigBox src={crewArt[slot.member]} alt="" />}
        onOpen={onWho}
      >
        <span className="nm">{name}</span>
        <span className="ln">{named.member(slot.member)?.old_trade}</span>
      </Pick>
      <Flags flags={flags} className="card-flags" />
      {gifts.length > 0 && (
        <div className="card-gifts">
          {gifts.map((trait) => (
            <GiftBadge
              key={trait.id}
              trait={trait.id}
              name={trait.name}
              member={name}
              onOpen={(anchor) =>
                toggle(anchor, {
                  label: `Gift: ${trait.name}`,
                  body: <EntryReading {...giftEntry(trait)} />,
                })
              }
            />
          ))}
        </div>
      )}
      <Pick
        cue="Change stance"
        label={stance ?? 'no stance'}
        className="stance"
        rot={index % 2 ? 0.8 : -0.8}
        busy={busy}
        onOpen={onStance}
      >
        {stance ?? (
          <span className="empty-t" aria-hidden="true">
            · · ·
          </span>
        )}
      </Pick>
      <Pick
        cue="Exchange"
        label={holding === null ? 'no item' : `${named.item(holding)}${slot.carriesItem ? '' : ', left at camp'}`}
        className="item"
        rot={index % 2 ? -0.6 : 0.7}
        busy={busy}
        onOpen={onItem}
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
}

/** The chosen rite and custom (a list, empty or of one), each whole with its picture, name and
 * words, under the loadout; nothing for an empty slot. A book 1100px wide or narrower has no
 * room for them (book.css): it reads them on the Rites & Customs spread. */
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
          sub: [
            named.member(choice.member)?.old_trade,
            m && forwardStatus(m),
            choice.flags.includes('job') ? 'works a job tonight' : null,
            choice.elsewhere ? 'on another card' : null,
          ]
            .filter(Boolean)
            .join(' · '),
          picture: crewPicture(choice.member),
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

  const chooseRite = (anchor: HTMLElement) =>
    toggle(
      anchor,
      prepPicker({
        title: 'Change rite',
        pieces: catalogue.rites,
        art: riteArt,
        none: 'No rite',
        current: form.rite,
        choose: (rite) => change(setRite(form, rite)),
      }),
    )

  const chooseCustom = (anchor: HTMLElement) =>
    toggle(
      anchor,
      prepPicker({
        title: 'Change custom',
        pieces: catalogue.customs,
        art: customArt,
        none: 'No custom',
        current: form.custom,
        choose: (custom) => change(setCustom(form, custom)),
      }),
    )

  const cards = form.forward.map((slot, i) => {
    if (slot === null) {
      const ask = anyone ? 'Who else steps forward?' : 'Who steps forward?'
      return (
        <div key={i} className="card empty" style={{ '--rot': `${CARD_ROT[i]}deg` }}>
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

  const rite = form.rite === null ? null : named.rite(form.rite)
  const custom = form.custom === null ? null : named.custom(form.custom)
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
          <div className="lab sec">Custom</div>
          <Pick
            cue="Change custom"
            label={custom ?? 'Add a custom'}
            className="custom"
            rot={0.9}
            busy={busy}
            onOpen={opens(chooseCustom)}
          >
            {custom ?? <span className="empty-t">Add a custom</span>}
          </Pick>
        </div>
      </div>
      <ChosenPrep
        rite={catalogue.rites.find((piece) => piece.id === form.rite)}
        customs={catalogue.customs.filter((piece) => piece.id === form.custom)}
      />
      {picker}
    </Page>
  )
}
