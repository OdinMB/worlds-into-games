// A loadout card on the Challenge's right page, one of the three slots of who steps forward. A
// filled card: the member's figure as the *Choose who* chip, over it the icon of a wound (top
// left) and along its bottom their gifts' pictures, each showing the gift in a tip on hover and
// focus and opening it in a reading (on a compact book one mark at its bottom right that reads
// them all, crew/CardGifts.tsx); then the stance, marked on ochre paper and asking *Choose a
// stance* until it is set, and the item, whose tip gives its description, as its Exchange picker
// does (ADR-0039). An empty card: the niche, asking who steps
// forward. Both stand the same height, whatever their words, so choosing someone moves neither the
// figures nor the page: each who chip makes room for both kinds of card's words, and an empty
// card keeps a filled one's stance and item room with hidden chips (challenge/challenge.css).

import type { ReactNode } from 'react'

import { crewArt } from '../art'
import { Pick, TipWords } from '../book/controls'
import { flagsOf, flagWords, names } from '../book/names'
import { EmptyNiche, FigBox, Flags, ItemPic } from '../book/paper'
import type { PageArgs } from '../book/spread'
import type { Toggle } from '../book/usePicker'
import { CardGifts } from '../crew/CardGifts'
import { heldItem } from '../items/holding'
import type { ForwardSlot } from './loadout'

const CARD_ROT = [-1.1, 0.8, -0.6]

/** Opens a card's picker on its chip, or null where the chip opens nothing. */
export type Open = ((anchor: HTMLElement) => void) | null

/** The longer of the empty card's two questions, which every card's who chip makes room for. */
export const WHO_ELSE = 'Who else steps forward?'

/** A card's who chip words over hidden copies of both kinds of card's (the longer question, and a
 * member's name and old trade), so every card stands as tall as the taller of them, filled or
 * empty, before and after anyone is chosen. */
function WhoWords({ children }: { children: ReactNode }) {
  return (
    <span className="who-w">
      <span className="who-t">{children}</span>
      <span className="who-room" aria-hidden="true">
        <span className="empty-t">{WHO_ELSE}</span>
      </span>
      <span className="who-room" aria-hidden="true">
        <span className="nm">·</span>
        <span className="ln">·</span>
      </span>
    </span>
  )
}

/** The room an empty card keeps for the stance and the item a filled card shows: the same chips,
 * hidden. */
function CardRoom() {
  return (
    <span className="card-room" aria-hidden="true">
      <Pick cue="" label="" className="stance" onOpen={null}>
        ·
      </Pick>
      <Pick cue="" label="" className="item" onOpen={null}>
        <ItemPic item="" />
        <span className="in">·</span>
      </Pick>
    </span>
  )
}

/** An empty loadout card: the niche as the *Choose who* chip, asking who steps forward (who else,
 * once someone has), and the room a filled card's stance and item take. */
export function EmptyCard({ index, ask, busy, onWho }: { index: number; ask: string; busy: boolean; onWho: Open }) {
  return (
    <div className="card empty" style={{ '--rot': `${CARD_ROT[index]}deg` }}>
      <div className="card-who">
        <Pick cue="Choose who" label={ask} className="who" busy={busy} before={<EmptyNiche />} onOpen={onWho}>
          <WhoWords>
            <span className="empty-t">{ask}</span>
          </WhoWords>
        </Pick>
      </div>
      <CardRoom />
    </div>
  )
}

/** A filled loadout card: the member's figure as the *Choose who* chip (named with their flags'
 * words), over it the icon of a wound and along its bottom the pictures of their gifts that have
 * one (`CardGifts`), then the stance and the item. Each `on*` opens its picker, or is null where it
 * opens nothing (while a threshold is told, or no item choices). */
export function FilledCard({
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
  const item = heldItem(catalogue, m)
  const stance = slot.stance === null ? null : named.stance(slot.stance)
  const flags = m ? flagsOf(m) : []
  const flagged = flagWords(flags)
  return (
    <div className="card" style={{ '--rot': `${CARD_ROT[index]}deg` }}>
      <div className="card-who">
        <Pick
          cue="Choose who"
          label={flagged ? `${name}, ${flagged}` : name}
          className="who"
          busy={busy}
          before={<FigBox src={crewArt[slot.member]} alt="" />}
          onOpen={onWho}
        >
          <WhoWords>
            <span className="nm">{name}</span>
            <span className="ln">{named.member(slot.member)?.old_trade}</span>
          </WhoWords>
        </Pick>
        <CardGifts name={name} traits={named.member(slot.member)?.traits ?? []} open={toggle} />
      </div>
      <Flags flags={flags} className="card-flags" />
      {/* a stance not yet set is marked on ochre paper, asking for one, until it is chosen */}
      <Pick
        cue={stance === null ? 'Choose a stance' : 'Change stance'}
        label={stance ?? 'no stance yet'}
        className={`stance ${stance === null ? 'unset' : ''}`}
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
        tip={item && <TipWords name={item.name} words={item.description} />}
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
