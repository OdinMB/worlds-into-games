// The Crew spread, under the Crew tab: one spread for the whole crew. Left: the crew's cartouche,
// where they camp (the resting place they stand at, by name, or a camp on the road), its picture
// under the moon (the resting place's, the wild camp's on the road), and the whole crew lined
// up under it in camp-line order, each in their standing (beside the figure the icon of a wound)
// with their status and a link to their details; the one shown is marked current, lifted on a
// pool of light. Who stayed behind keeps their place in the line, drawn as a grey shade of
// themselves. Right: that member's name, old trade, status and the same icon; their marks
// (crew/marks.ts), on a wide book under *Gifts* each gift with its picture and cost on a paper
// slip of its own, and under *Wounds and scars* the wound on a torn umber slip, a lone scar on a
// sand one (on its chip beside a wound, for room) and two or more scars on their one chip, and on
// a narrower one chips with their names
// (a gift's with its picture) that open the same in a reading (ADR-0026); what they carry, on a
// wide book one slip with the item's picture, the Exchange icon pinned over it (a spare, another
// walker's item, or putting it down), its name and description, and on a narrower one the
// Exchange chip and the start of the description on a chip that reads the rest; and what they
// remember. On a wide book each part opens with its label on a short dashed rule. Choosing a
// member on the left redraws the right page in place, with no turn (ADR-0027). Of one who stayed
// behind the right page says where, and leaves out what they carry. Its own styles: crew/crew.css.

import './crew.css'

import type { Member } from '../api/types'
import { Page } from '../book/Book'
import { ExchangeIcon, Pick } from '../book/controls'
import { flagsOf, flagWords, names, type Names } from '../book/names'
import { Cartouche, Cut, FigBox, Flags, GiftPic, ItemPic, Piece, Placard } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import { toHash } from '../book/route'
import { reading, type PageArgs } from '../book/spread'
import { usePicker, type PickerSpec, type Toggle } from '../book/usePicker'
import { thresholdName } from '../end/ending'
import { exchangeOption, exchangeOptions, type ExchangeOption } from '../items/holding'
import { words } from '../world/world'
import { EntryReading } from './EntryReading'
import { marks, onSlip, type Mark } from './marks'

/** Whether the member stayed behind, and so can no longer be chosen for anything. */
const behind = (member: Member | undefined): boolean => member?.status === 'lost'

/** A lineup tag's words: the member's status, and the first wound they carry; or that they stayed
 * behind. */
function statusWords(member: Member): string[] {
  if (behind(member)) return ['stayed behind']
  const wound = member.wounds.at(0)
  return wound === undefined ? [member.status] : [member.status, wound.name]
}

export function CrewLeft({ data, id }: PageArgs & { id: string }) {
  const { run, catalogue } = data
  const named = names(catalogue)
  const rest = run.rest
  return (
    <Page side="l" view="crew">
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          The Crew
        </h2>
        <p className="who">{rest === null ? words.between : `at ${rest.name}`}</p>
      </Cartouche>
      <div className="campstage">
        <Piece className="moon" />
        {rest === null ? (
          <Cut
            of={{ kind: 'book', id: 'camp' }}
            className="vign"
            alt={words.camp_alt}
          />
        ) : (
          <Cut of={{ kind: 'place', id: rest.place }} className="vign" alt={rest.name} />
        )}
      </div>
      <nav className="lineup" aria-label="The crew">
        <Piece className="floor" />
        <div className="crewline">
          {run.crew.map((member) => {
            const name = named.crew(member.member)
            const status = statusWords(member)
            const shown = member.member === id
            return (
              <a
                key={member.member}
                className={behind(member) ? 'campfig behind' : 'campfig'}
                href={toHash({ kind: 'crew', id: member.member })}
                aria-current={shown || undefined}
                aria-label={`${name}, ${status.join(', ')}`}
              >
                <span className="cf-fig">
                  <FigBox member={member.member} />
                  {!behind(member) && <Flags flags={flagsOf(member)} />}
                </span>
                <span className="tag">
                  <span>
                    <span className="nm">{name}</span>
                    {status.map((word) => (
                      <span key={word} className="st">
                        {word}
                      </span>
                    ))}
                  </span>
                </span>
              </a>
            )
          })}
        </div>
      </nav>
    </Page>
  )
}

const TRAIT_ROT = [-0.8, 0.6, -0.5, 0.7]

/** The reading a mark's chip opens, and a gift's slip: every entry it holds. */
function MarkReading({ mark }: { mark: Mark }) {
  return (
    <>
      {mark.entries.map((entry, i) => (
        <EntryReading key={i} {...entry} />
      ))}
    </>
  )
}

/** A mark's chip: a gift's picture, its kind and name (the first scar's, and how many more), cue
 * Read, opening its entries in a reading. */
function MarkChip({ mark, rot, toggle }: { mark: Mark; rot: number; toggle: Toggle }) {
  const more = mark.more > 0 ? `and ${mark.more} more` : null
  const name = more === null ? mark.name : `${mark.name} ${more}`
  const trait = mark.entries[0]?.trait
  return (
    <Pick
      cue="Read"
      label={`${mark.kind}, ${name}`}
      className={`mark mark-${mark.kind.toLowerCase()}`}
      rot={rot}
      onOpen={(anchor) => toggle(anchor, { label: `${mark.kind}: ${name}`, body: <MarkReading mark={mark} /> })}
    >
      {trait !== undefined && <GiftPic trait={trait} className="mark-pic" />}
      <span className="lab terra">{mark.kind}</span> <span className="tn">{mark.name}</span>
      {more && <i className="more">{more}</i>}
    </Pick>
  )
}

/** A wound or scar written out whole: the wound on a torn umber slip, a lone scar on a plain sand
 * one (its chip beside a wound), and two or more scars still their one chip (`onSlip`). */
function Hurt({ mark, all, rot, toggle }: { mark: Mark; all: Mark[]; rot: number; toggle: Toggle }) {
  if (!onSlip(mark, all)) return <MarkChip mark={mark} rot={rot} toggle={toggle} />
  return (
    <Placard className={`hurt-slip ${mark.kind === 'Wound' ? 'wound-slip' : 'scar-slip'}`} rot={rot}>
      <MarkReading mark={mark} />
    </Placard>
  )
}

/** The member's marks both ways: whole, under *Gifts* each gift on its own slip, and under
 * *Wounds and scars*, where there are any, the wound and a lone scar on slips and two or more
 * scars still their one chip, so the page holds however many the road gives; and as chips that
 * read them. */
function Marks({ marked, toggle }: { marked: Mark[]; toggle: Toggle }) {
  const rot = (i: number) => TRAIT_ROT[i % TRAIT_ROT.length]
  const gifts = marked.filter((mark) => mark.kind === 'Gift')
  const hurts = marked.filter((mark) => mark.kind !== 'Gift')
  return (
    <>
      <div className="cr-part whole-only">
        <div className="lab cr-sec">Gifts</div>
        <div className="marks-whole">
          {gifts.map((mark, i) => (
            <Placard key={mark.id} className="gift-slip" rot={rot(i)}>
              <MarkReading mark={mark} />
            </Placard>
          ))}
        </div>
      </div>
      {hurts.length > 0 && (
        <div className="cr-part whole-only">
          <div className="lab cr-sec">Wounds and scars</div>
          <div className="marks-whole">
            {hurts.map((mark, i) => (
              <Hurt key={mark.id} mark={mark} all={marked} rot={rot(gifts.length + i)} toggle={toggle} />
            ))}
          </div>
        </div>
      )}
      <div className="traits compact-only">
        {marked.map((mark, i) => (
          <MarkChip key={mark.id} mark={mark} rot={rot(i)} toggle={toggle} />
        ))}
      </div>
    </>
  )
}

/** The Exchange picker for a member: what they hold, marked, then the exchanges (a spare, another
 * walker's item, or putting it down); choosing one hands on its item, or null to put it down. */
function exchangePicker(
  named: Names,
  holding: string | null,
  choices: ExchangeOption[],
  choose: (item: string | null) => void,
): PickerSpec {
  const kept: PickerOption[] =
    holding === null
      ? []
      : [{ key: 'held', label: named.item(holding), picture: <ItemPic item={holding} className="opic" />, chosen: true }]
  const offered = choices.map((choice): PickerOption => {
    const { item, ...option } = exchangeOption(choice, named, 'with the spares')
    return { ...option, picture: item === null ? undefined : <ItemPic item={item} className="opic" /> }
  })
  return {
    title: 'Exchange',
    options: [...kept, ...offered],
    onChoose: (index) => {
      const choice = choices[index - kept.length]
      if (choice !== undefined) choose(choice.item)
    },
  }
}

/** What the member carries both ways: whole, one slip with the item's picture, the Exchange icon
 * pinned over it, its name and description (or *nothing*, with the icon alone, since the picker still
 * offers spares and swaps); and as the Exchange chip with the description's start on a chip that
 * reads the rest. The exchange opens nothing while a threshold is told or where there is nothing
 * to exchange. */
function Carries({
  data,
  actions,
  id,
  holding,
  toggle,
}: PageArgs & { id: string; holding: string | null; toggle: Toggle }) {
  const { run, catalogue, busy } = data
  const named = names(catalogue)
  const item = holding === null ? undefined : catalogue.items.find((i) => i.id === holding)
  const held = holding === null ? 'nothing' : named.item(holding)
  const choices = exchangeOptions(run, id)
  const exchange = (anchor: HTMLElement) =>
    toggle(anchor, exchangePicker(named, holding, choices, (item) => void actions.exchange(id, item)))
  const open = reading(data) || choices.length === 0 ? null : exchange
  return (
    <div className="carries">
      <span className="lab cr-sec">Carries</span>
      <Placard className="carry-slip whole-only" rot={-0.8}>
        <div className="cs-pics">
          {holding !== null && <ItemPic item={holding} className="cs-pic" />}
          {open && <ExchangeIcon item={held} busy={busy} onOpen={open} />}
        </div>
        <div className="cs-text">
          {holding === null ? (
            <p className="cs-none">nothing</p>
          ) : (
            <>
              <h3 className="trait">{held}</h3>
              {item?.description && <p className="cs-words">{item.description}</p>}
            </>
          )}
        </div>
      </Placard>
      <div className="carry-chips compact-only">
        <Pick
          cue="Exchange"
          label={held}
          className="itemcard"
          rot={-1.2}
          busy={busy}
          before={holding === null ? undefined : <ItemPic item={holding} />}
          onOpen={open}
        >
          {holding === null ? <span className="empty-t">nothing</span> : <span className="in">{held}</span>}
        </Pick>
        {holding !== null && item?.description ? (
          <Pick
            cue="Read"
            label={held}
            className="idesc"
            rot={0.6}
            onOpen={(anchor) =>
              toggle(anchor, {
                label: held,
                body: <EntryReading kind="Carries" name={held} line={item.description} />,
              })
            }
          >
            <span className="id-t">{item.description}</span>
          </Pick>
        ) : (
          <span />
        )}
      </div>
    </div>
  )
}

export function CrewRight({ data, actions, id }: PageArgs & { id: string }) {
  const { run, catalogue } = data
  const named = names(catalogue)
  const { toggle, picker } = usePicker()
  const member = run.crew.find((m) => m.member === id)
  const gone = behind(member)
  const flags = member && !gone ? flagsOf(member) : []
  const flagged = flagWords(flags, member?.status)
  return (
    <Page side="r" view="crew" problems={data.problems}>
      <header className="cr-head">
        <h2 className="name">{named.crew(id)}</h2>
        <p className="who">{named.member(id)?.old_trade}</p>
        {member && (
          <span className="status">
            {gone ? `stayed behind at ${thresholdName(run.history, member.lost_at)}` : member.status}
          </span>
        )}
        <Flags flags={flags} />
        {flagged && <span className="vh">{flagged}</span>}
      </header>
      <Marks marked={marks(named.member(id)?.traits ?? [], member)} toggle={toggle} />
      {!gone && <Carries data={data} actions={actions} id={id} holding={member?.item ?? null} toggle={toggle} />}
      <div className="remem">
        <span className="lab cr-sec">Remembers</span>
        <p className="read-s">{named.member(id)?.history}</p>
      </div>
      {picker}
    </Page>
  )
}
