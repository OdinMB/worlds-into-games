// The Resting place spread, while the crew stand at a resting place whose visit is open, beside
// the next threshold's Challenge. Left: the place's name on its cartouche, its picture on the
// stage under the moon (the wild camp until it has its own, art.ts), its description on a
// placard, and what the crew have heard of the road ahead (rest/HeardAhead.tsx). Right: the
// lanterns of the actions left, beside a line naming the next challenge, whose Set out ends the
// stay; then each of the place's actions as an adorned button with its cost, or its cost and why
// it is not offered (rest/restFlow.ts, rest/words.ts), marked once taken; on a book wider than
// 1100px what each does is written under it (its words, and the items a trade gains or the rites
// and customs a learn teaches, pictured), and on a narrower one a Read chip at the foot opens them
// all (ADR-0026). Pressing an action opens the page's picker for each choice it needs
// (rest/restPicker.tsx), then sends it; a refusal shows on the slip at the page's foot. The foot
// turns to the Challenge.

import type { Rest, RestAction, RestEffect, RunView } from '../api/types'
import { placePicture, prepArt } from '../art'
import { Page } from '../book/Book'
import { ReadingChip, RestActionButton, Ticket } from '../book/controls'
import { cardinal, counted, names, type Names } from '../book/names'
import { Cartouche, Cut, ItemPic, Lanterns, Pic, Piece, Placard } from '../book/paper'
import { CHALLENGE, toHash } from '../book/route'
import type { PageArgs } from '../book/spread'
import { usePicker } from '../book/usePicker'
import { HeardAhead } from './HeardAhead'
import { knownPieces, whyNot } from './restFlow'
import { asksFirst, chooseAndTake, type RestBook } from './restPicker'
import { costLine, costWords } from './words'

/** A Resting place page's arguments: the run's open visit among them. */
type RestArgs = PageArgs & { rest: Rest }

const DOES = 'What each does'

/** The visit's limit in words, "Three at most", from how many actions it allows. */
const atMost = (limit: number) => `${cardinal(limit)} at most`

export function RestLeft({ rest, data }: RestArgs) {
  const { toggle, picker } = usePicker()
  return (
    <Page side="l" view="rest">
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {rest.name}
        </h2>
        <p className="who">a resting place</p>
      </Cartouche>
      <div className="campstage">
        <Piece className="moon" />
        <Cut src={placePicture(rest.place)} className="vign" />
      </div>
      <Placard className="rest-desc">
        <p className="read dc">{rest.description}</p>
      </Placard>
      <HeardAhead run={data.run} toggle={toggle} />
      {picker}
    </Page>
  )
}

/** What an action gives that its words may not name exactly: the items a trade gains, and the
 * rites and customs a learn teaches, those the crew know faded; nothing for a recon or a tend,
 * whose words say how far it reaches or whose wounds it closes. */
function Gives({ effect, run, named }: { effect: RestEffect; run: RunView; named: Names }) {
  switch (effect.kind) {
    case 'trade':
      return (
        <p className="ra-gives">
          <span className="lab">Gains</span>
          {effect.gains.map((item) => (
            <span key={item} className="ra-g">
              <ItemPic item={item} className="ra-pic" />
              {named.item(item)}
            </span>
          ))}
        </p>
      )
    case 'learn': {
      const known = knownPieces(run)
      return (
        <p className="ra-gives">
          <span className="lab">Teaches one of</span>
          {effect.teaches.map((piece) => (
            <span key={piece} className={`ra-g ${known.has(piece) ? 'had' : ''}`}>
              <Pic src={prepArt(piece)} className="ra-pic" />
              <span>
                {named.prep(piece) ?? piece}
                {known.has(piece) && <i>, known</i>}
              </span>
            </span>
          ))}
        </p>
      )
    }
    case 'recon':
    case 'tend':
      return null
  }
}

/** What an action does: its words, then what it gives. */
function Does({ action, run, named }: { action: RestAction; run: RunView; named: Names }) {
  return (
    <>
      <p className="ra-words">{action.description}</p>
      <Gives effect={action.effect} run={run} named={named} />
    </>
  )
}

/** The reading the foot's chip opens on a narrower book: the visit's limit, then each action with
 * its cost and what it does. */
function DoesReading({ rest, limit, run, named }: { rest: Rest; limit: number; run: RunView; named: Names }) {
  return (
    <>
      <div className="pk-h">
        <span className="lab">{DOES}</span>
      </div>
      <p className="ra-stay">{atMost(limit)}; setting out ends the stay.</p>
      <ul className="ra-read">
        {rest.actions.map((action) => (
          <li key={action.id}>
            <h3 className="art-nm">{action.name}</h3>
            <p className="art-meta">{costWords(action)}</p>
            <Does action={action} run={run} named={named} />
          </li>
        ))}
      </ul>
    </>
  )
}

export function RestRight({ data, actions, rest }: RestArgs) {
  const { run, catalogue, busy } = data
  const named = names(catalogue)
  const { toggle, open, picker } = usePicker()
  /** How many actions the visit allows: those taken and those left. */
  const limit = rest.actions.filter((action) => action.taken).length + rest.actions_left
  const book: RestBook = { run, catalogue, named }
  return (
    <Page
      side="r"
      view="rest"
      problems={data.problems}
      back={
        <ReadingChip
          title={DOES}
          line={`${counted(rest.actions.length, 'action', 'actions') ?? 'none'}, up to ${cardinal(limit).toLowerCase()}`}
          rot={-0.8}
          className="back compact-only"
          onOpen={(anchor) =>
            toggle(anchor, { label: DOES, body: <DoesReading rest={rest} limit={limit} run={run} named={named} /> })
          }
        />
      }
      foot={<Ticket href={toHash(CHALLENGE)}>To the Challenge</Ticket>}
    >
      <div className="rest-head">
        <Lanterns slots={limit} left={rest.actions_left} />
        <p className="rest-on">
          {atMost(limit)}; setting out for {run.next.challenge.name} ends the stay.
        </p>
      </div>
      <ul className="rest-acts">
        {rest.actions.map((action) => (
          <li key={action.id} className="ract">
            <RestActionButton
              title={action.name}
              cost={costLine(run, action)}
              taken={action.taken}
              disabled={whyNot(run, action) !== null}
              asks={asksFirst(run, action)}
              busy={busy}
              onClick={(anchor) =>
                chooseAndTake({ toggle, open }, anchor, book, action, (request) => void actions.rest(request))
              }
            />
            <div className="ra-does whole-only">
              <Does action={action} run={run} named={named} />
            </div>
          </li>
        ))}
      </ul>
      {picker}
    </Page>
  )
}
