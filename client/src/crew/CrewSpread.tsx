// The Crew spread, under the Crew tab: one spread for the whole crew. Left: the crew's cartouche,
// whether tonight is a settlement or a wild camp, the camp under the moon, and the walking crew
// lined up under it in camp-line order, each in their standing (a lantern beside those on a job)
// with their status and a link to their details; the one shown is marked current. Right: that
// member's name, old trade and status; their marks (crew/marks.ts), on a wide book each gift with
// its cost on a paper slip of its own, the wound and a lone scar written out and two or more
// scars on their one chip, and on a narrower one chips with their names that open the same in a
// reading (ADR-0026); what they carry, on a wide book one slip with the item's picture, the
// Exchange icon beside it (a spare, another walker's item, or putting it down), its name and
// description, and on a narrower one the Exchange chip and the start of the description on a
// chip that reads the rest; and what they remember. Choosing a member on the left redraws the
// right page in place, with no turn (ADR-0027). Who stayed behind is told on History and at the
// run's end, not here.

import { crewArt, uiArt } from '../art'
import { Page } from '../book/Book'
import { ExchangeIcon, Pick } from '../book/controls'
import { campStatus, crewStatus, names, shapeOf, type Names } from '../book/names'
import { Cartouche, Cut, FigBox, ItemPic, Piece, Placard } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import { toHash } from '../book/route'
import { reading, type PageArgs } from '../book/spread'
import { usePicker, type PickerSpec, type ReadingSpec } from '../book/usePicker'
import { exchangeOptions, walking, type ExchangeOption } from '../camp/night'
import { marks, type Mark } from './marks'

type Toggle = (anchor: HTMLElement, spec: PickerSpec | ReadingSpec) => void

export function CrewLeft({ data, id }: PageArgs & { id: string }) {
  const { run, catalogue } = data
  const named = names(catalogue)
  return (
    <Page side="l" view="crew">
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          The Crew
        </h2>
        <p className="who">{run.night.settlement ? 'a settlement' : 'a wild camp'}</p>
      </Cartouche>
      <div className="campstage">
        <Piece className="moon" />
        <Cut
          src={uiArt.campWild}
          className="vign"
          alt="The camp: a tent, a fire, the well frame and a kneeling camel"
        />
      </div>
      <nav className="lineup" aria-label="The crew">
        <Piece className="floor" />
        <div className="crewline">
          {walking(run).map((member) => {
            const name = named.crew(member.member)
            const status = campStatus(run, member)
            const shape = shapeOf(run, member)
            const watching = shape === 'weary'
            const shown = member.member === id
            return (
              <a
                key={member.member}
                className={`campfig ${watching ? 'watching' : ''}`}
                href={toHash({ kind: 'crew', id: member.member })}
                aria-current={shown || undefined}
                aria-label={`${name}, ${status.filter(Boolean).join(', ')}`}
              >
                <span className="cf-fig">
                  <FigBox src={crewArt[member.member]} alt="" shape={shape} />
                  {watching && <Cut src={uiArt.lantern} className="lantern" />}
                </span>
                <span className="tag">
                  <span>
                    <span className="nm">{name}</span>
                    <span className="st">{status[0]}</span>
                    {status[1] && <span className="st">{status[1]}</span>}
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

/** One entry of a reading on this page: what it is and its name, then its words, then any cost
 * under a dashed rule (a gift's or scar's; a wound's cost is its words). */
function EntryReading({ kind, name, line, cost }: { kind: string; name: string; line: string; cost?: string }) {
  return (
    <div className="mark-read">
      <div className="head">
        <span className="lab terra">{kind}</span>
        <h3 className="trait">{name}</h3>
      </div>
      <p className="line">{line}</p>
      {cost !== undefined && (
        <p className="cost">
          <span className="lab">Cost</span>&ensp;<i>{cost}</i>
        </p>
      )}
    </div>
  )
}

/** The reading a mark's chip opens: every entry it holds. */
function MarkReading({ mark }: { mark: Mark }) {
  return (
    <>
      {mark.entries.map((entry, i) => (
        <EntryReading key={i} {...entry} />
      ))}
    </>
  )
}

/** A mark's chip: its kind and name (the first scar's, and how many more), cue Read, opening its
 * entries in a reading. */
function MarkChip({ mark, rot, toggle }: { mark: Mark; rot: number; toggle: Toggle }) {
  const more = mark.more > 0 ? `and ${mark.more} more` : null
  const name = more === null ? mark.name : `${mark.name} ${more}`
  return (
    <Pick
      cue="Read"
      label={`${mark.kind}, ${name}`}
      className={`mark mark-${mark.kind.toLowerCase()}`}
      rot={rot}
      onOpen={(anchor) => toggle(anchor, { label: `${mark.kind}: ${name}`, body: <MarkReading mark={mark} /> })}
    >
      <span className="lab terra">{mark.kind}</span> <span className="tn">{mark.name}</span>
      {more && <i className="more">{more}</i>}
    </Pick>
  )
}

/** The member's marks both ways: whole, each gift on its own slip, the wound and a lone scar
 * written out, and two or more scars still their one chip, so the page holds however many the
 * road gives; and as chips that read them. */
function Marks({ marked, toggle }: { marked: Mark[]; toggle: Toggle }) {
  const rot = (i: number) => TRAIT_ROT[i % TRAIT_ROT.length]
  return (
    <>
      <div className="marks-whole whole-only">
        {marked.map((mark, i) => {
          switch (mark.kind) {
            case 'Gift':
              return (
                <Placard key={mark.id} className="gift-slip" rot={rot(i)}>
                  <MarkReading mark={mark} />
                </Placard>
              )
            case 'Scars':
              return <MarkChip key={mark.id} mark={mark} rot={rot(i)} toggle={toggle} />
            default:
              return <MarkReading key={mark.id} mark={mark} />
          }
        })}
      </div>
      <div className="traits compact-only">
        {marked.map((mark, i) => (
          <MarkChip key={mark.id} mark={mark} rot={rot(i)} toggle={toggle} />
        ))}
      </div>
    </>
  )
}

/** The Exchange picker for a member: what they hold, marked, then the night's exchanges (a spare,
 * another walker's item, or putting it down); choosing one hands on its item, or null to put it
 * down. */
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
  const offered = choices.map(
    (choice): PickerOption =>
      choice.kind === 'down'
        ? { key: 'down', label: 'Put it down', sub: 'with the spares' }
        : {
            key: `${choice.kind}:${choice.item}`,
            label: named.item(choice.item),
            sub: choice.kind === 'spare' ? 'from the spares' : `swap with ${named.crew(choice.holder)}`,
            picture: <ItemPic item={choice.item} className="opic" />,
          },
  )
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
 * beside it, its name and description (or *nothing*, with the icon alone, since the picker still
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
      <span className="lab">Carries</span>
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
  const member = walking(run).find((m) => m.member === id)
  return (
    <Page side="r" view="crew" problems={data.problems}>
      <header className="cr-head">
        <h2 className="name">{named.crew(id)}</h2>
        <p className="who">{named.member(id)?.old_trade}</p>
        {member && <span className="status">{crewStatus(run, member)}</span>}
      </header>
      <Marks marked={marks(named.member(id)?.traits ?? [], member)} toggle={toggle} />
      <Carries data={data} actions={actions} id={id} holding={member?.item ?? null} toggle={toggle} />
      <div className="remem">
        <span className="lab">Remembers</span>
        <p className="read-s">{named.member(id)?.history}</p>
      </div>
      {picker}
    </Page>
  )
}
