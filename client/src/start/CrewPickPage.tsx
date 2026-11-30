// The start of a run, in the book's shell with no tabs: pick five of the crew to walk the road,
// or have five drawn at random into the slots, to keep or change; either way the run begins only
// with Set out. Left: the ten who might sign on, and under them the ticket that draws five at
// random, a fresh five each press, in place of the whole pick, said to a screen reader in a live
// region since focus stays on the ticket. Right: the crew of five as slots,
// each drawn as a loadout card draws its
// member (the figure over the name and old trade on the pale tag, which takes the member off again
// when pressed, and their gifts' pictures, each opening the gift in a reading, or on a compact
// book one mark that reads them all, crew/CardGifts.tsx), and under the tag
// the one item each brings, the run's only items at its start (ADR-0037), its name and description
// in the same tip a loadout card's item shows on hover and focus, and in a reading when pressed
// (the ten on the left page show none); an empty slot the niche
// alone; then Set out with these five, which says how many are left to pick while it waits. Its
// own styles: start/crewPick.css.

import './crewPick.css'

import { useRef, useState } from 'react'

import type { Catalogue, CrewMember, NewRunRequest, Piece } from '../api/types'
import { crewArt } from '../art'
import { Book, Page } from '../book/Book'
import { ItemBadge, SetOut, Ticket } from '../book/controls'
import { cardinal, listed, names } from '../book/names'
import { Cartouche, EmptyNiche, FigBox } from '../book/paper'
import { usePicker, type Toggle } from '../book/usePicker'
import { CardGifts } from '../crew/CardGifts'
import { EntryReading } from '../crew/EntryReading'
import { canBegin, CREW_SIZE, drawFive, togglePick, toNewRunRequest } from './crewPick'

interface Props {
  catalogue: Catalogue
  busy: boolean
  problems: string[]
  onBegin: (request: NewRunRequest) => void
}

const SLOT_ROT = [-1.1, 0.8, -0.6, 0.9, -0.8]

/** Why Set out with these five waits: how many are left to pick (*Pick three more*). */
function toPick(picked: string[]): string {
  const left = CREW_SIZE - picked.length
  return picked.length === 0 ? `Pick ${cardinal(left).toLowerCase()}` : `Pick ${cardinal(left).toLowerCase()} more`
}

/** A picked member's slot: their figure and tag, pressed to take them off, their gifts, and under
 * the tag the item they bring, which shows its details on hover and focus and opens them in a
 * reading when pressed. */
function FilledSlot({
  member,
  item,
  onTakeOff,
  toggle,
}: {
  member: CrewMember
  /** The item they bring. */
  item: Piece | undefined
  onTakeOff: () => void
  toggle: Toggle
}) {
  return (
    <>
      <div className="card-who">
        {/* The card turns; the figure on it does not turn again. */}
        <button
          type="button"
          className="pick who"
          style={{ '--rot': '0deg' }}
          data-cue="Take off"
          aria-label={`Take off: ${member.name}, ${member.old_trade}`}
          onClick={onTakeOff}
        >
          <FigBox src={crewArt[member.id]} alt="" />
          <span className="chip">
            <span className="pp">
              <span className="nm">{member.name}</span>
              <span className="ln">{member.old_trade}</span>
            </span>
            <i className="pin" aria-hidden="true" />
          </span>
        </button>
        <CardGifts name={member.name} traits={member.traits} open={toggle} />
      </div>
      {item && (
        <ItemBadge
          item={item}
          member={member.name}
          onOpen={(anchor) =>
            toggle(anchor, {
              label: `Item: ${item.name}`,
              body: <EntryReading kind="Item" name={item.name} line={item.description} />,
            })
          }
        />
      )}
    </>
  )
}

export function CrewPickPage({ catalogue, busy, problems, onBegin }: Props) {
  const [picked, setPicked] = useState<string[]>([])
  const { toggle, picker } = usePicker()
  const members = new Map(catalogue.crew.map((member) => [member.id, member]))
  const named = names(catalogue)
  const slots = Array.from({ length: CREW_SIZE }, (_, i) => picked[i] ?? null)
  /** The left page's figure buttons by member, where focus goes when a slot is emptied. */
  const signons = useRef(new Map<string, HTMLButtonElement>())
  /** Picks a member, or takes them off again if they are picked. */
  const choose = (id: string) => setPicked((current) => togglePick(current, id))
  /** Takes a member off from their slot, whose button goes with them: focus moves to their figure
   * among the ten, rather than falling to the page. */
  const takeOff = (id: string) => {
    choose(id)
    signons.current.get(id)?.focus()
  }
  /** The last draw's five, said in words. */
  const [drawn, setDrawn] = useState('')
  /** Fills the slots with five drawn at random, in place of the whole pick. */
  const draw = () => {
    const five = drawFive(catalogue.crew.map((member) => member.id))
    setPicked(five)
    setDrawn(`Drawn: ${listed(five.map((id) => named.crew(id)))}`)
  }

  return (
    <Book>
      <div className="pages">
        <Page side="l" view="pick">
          <Cartouche>
            <h2 className="title" tabIndex={-1} data-start>
              Who signs on
            </h2>
          </Cartouche>
          <div className="pick-grid">
            {catalogue.crew.map((member) => {
              const chosen = picked.includes(member.id)
              return (
                <button
                  key={member.id}
                  type="button"
                  className="signon"
                  aria-pressed={chosen}
                  aria-label={`${member.name}, ${member.old_trade}`}
                  ref={(button) => {
                    if (button) signons.current.set(member.id, button)
                    else signons.current.delete(member.id)
                  }}
                  onClick={() => choose(member.id)}
                >
                  <FigBox src={crewArt[member.id]} alt="" className="bust" />
                  <span className="tag">
                    <span>
                      <span className="nm">{member.name}</span>
                      <span className="st">{member.old_trade}</span>
                    </span>
                  </span>
                </button>
              )
            })}
          </div>
          <div className="draw-row">
            <Ticket disabled={busy} onClick={draw}>
              Draw five at random
            </Ticket>
          </div>
          {/* what a draw put in the slots, for a screen reader: focus stays on the ticket */}
          <p className="vh" aria-live="polite">
            {drawn}
          </p>
        </Page>
        <Page side="r" view="pick" problems={problems}>
          <div className="lab sec">
            The crew of five <span className="soft">· {picked.length} of {CREW_SIZE} picked</span>
          </div>
          <ul className="pick-slots">
            {slots.map((id, i) => {
              const member = id === null ? undefined : members.get(id)
              return (
                <li
                  key={id ?? `empty-${i}`}
                  className={`card ${member ? '' : 'empty'}`}
                  style={{ '--rot': `${SLOT_ROT[i]}deg` }}
                >
                  {member ? (
                    <FilledSlot
                      member={member}
                      item={catalogue.items.find((piece) => piece.id === member.starting_item)}
                      onTakeOff={() => takeOff(member.id)}
                      toggle={toggle}
                    />
                  ) : (
                    <>
                      <EmptyNiche />
                      <span className="vh">no one yet</span>
                    </>
                  )}
                </li>
              )
            })}
          </ul>
          <div className="begin">
            <SetOut
              busy={busy}
              why={canBegin(picked) ? null : toPick(picked)}
              onClick={() => onBegin(toNewRunRequest(picked))}
            >
              Set out with these five
            </SetOut>
          </div>
          {picker}
        </Page>
      </div>
    </Book>
  )
}
