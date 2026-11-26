// A crew member's spread, reached from the camp line. Left: the member centre stage under the
// arch, their name, old trade and standing. Right: each trait (Gift and Cost), each wound and
// scar, what they carry (the Exchange chip: a spare, another walker's item, or putting it down)
// and what they remember. The other walking members wait in the stage wings, two to a page; a
// click turns to them.

import type { Member, Trait } from '../api/types'
import { crewArt } from '../art'
import { Page, type Side } from '../book/Book'
import { Pick } from '../book/controls'
import { crewStatus, names, type Names } from '../book/names'
import { Cartouche, Cut, ItemPic, Placard, Pool, Stage } from '../book/paper'
import type { PickerOption } from '../book/Picker'
import { toHash } from '../book/route'
import { reading, type PageArgs } from '../book/spread'
import { usePicker } from '../book/usePicker'
import { exchangeOptions, walking } from '../camp/night'

/** The members waiting offstage on one side: the first two others on the left, the rest on the
 * right. */
function Wings({ others, side, named }: { others: Member[]; side: Side; named: Names }) {
  const group = side === 'l' ? others.slice(0, 2) : others.slice(2)
  return (
    <nav className={`sw-wing ${side}`} aria-label="The crew in the wings">
      {group.map((member, i) => {
        const name = named.crew(member.member)
        const src = crewArt[member.member]
        return (
          <a
            key={member.member}
            className={`sw-who s${i}`}
            href={toHash({ kind: 'crew', id: member.member })}
            aria-label={`${name}, waiting in the wings`}
          >
            <span className="pc pool sw-pool">
              <i />
            </span>
            {src && <Cut src={src} />}
            <span className="sw-tag">
              <span>{name}</span>
            </span>
          </a>
        )
      })}
      <span className="sw-leg" aria-hidden="true">
        <i />
      </span>
    </nav>
  )
}

/** The member on show and the other walkers, who wait in the wings. */
function onStage(data: PageArgs['data'], id: string) {
  const member = walking(data.run).find((m) => m.member === id)
  const others = walking(data.run).filter((m) => m.member !== id)
  return { member, others }
}

export function CrewLeft({ data, folio, id }: PageArgs & { id: string }) {
  const { run, catalogue } = data
  const named = names(catalogue)
  const { member, others } = onStage(data, id)
  const src = crewArt[id]
  return (
    <Page
      side="l"
      view="crew"
      className="sw-pad-l"
      head="The Crew"
      folio={folio}
      wings={<Wings others={others} side="l" named={named} />}
    >
      <Stage className="s-crew">
        <Pool className="cx" />
        {src && <Cut src={src} className="big cx" alt={named.crew(id)} />}
      </Stage>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {named.crew(id)}
        </h2>
        <p className="who">{named.member(id)?.old_trade}</p>
        {member && <span className="status">{crewStatus(run, member)}</span>}
      </Cartouche>
    </Page>
  )
}

const TRAIT_ROT = [-0.8, 0.6, -0.5, 0.7]

/** A trait, or the scar a tended wound left: its gift and its cost. */
function TraitCard({ kind, trait, rot }: { kind: 'Gift' | 'Scar'; trait: Trait; rot: number }) {
  return (
    <Placard className="gift" rot={rot}>
      <div className="head">
        <span className="lab terra">{kind}</span>
        <h3 className="trait">{trait.name}</h3>
      </div>
      <p className="read-s line">{trait.gift}</p>
      <p className="read-s cost">
        <span className="lab">Cost</span>&ensp;<i>{trait.cost}</i>
      </p>
    </Placard>
  )
}

export function CrewRight({ data, actions, folio, id }: PageArgs & { id: string }) {
  const { run, catalogue, busy } = data
  const named = names(catalogue)
  const { toggle, picker } = usePicker()
  const { member, others } = onStage(data, id)
  const traits = named.member(id)?.traits ?? []
  const holding = member?.item ?? null
  const item = holding === null ? undefined : catalogue.items.find((i) => i.id === holding)
  const choices = exchangeOptions(run, id)

  function exchange(anchor: HTMLElement) {
    const options: PickerOption[] = []
    if (holding !== null) {
      options.push({
        key: 'held',
        label: named.item(holding),
        picture: <ItemPic item={holding} className="opic" />,
        chosen: true,
      })
    }
    for (const choice of choices) {
      if (choice.kind === 'down') {
        options.push({ key: 'down', label: 'Put it down', sub: 'with the spares' })
      } else {
        options.push({
          key: `${choice.kind}:${choice.item}`,
          label: named.item(choice.item),
          sub: choice.kind === 'spare' ? 'from the spares' : `swap with ${named.crew(choice.holder)}`,
          picture: <ItemPic item={choice.item} className="opic" />,
        })
      }
    }
    const offset = holding === null ? 0 : 1
    toggle(anchor, {
      title: 'Exchange',
      options,
      onChoose: (index) => {
        const choice = choices[index - offset]
        if (choice !== undefined) void actions.exchange(id, choice.item)
      },
    })
  }

  return (
    <Page
      side="r"
      view="crew"
      className="sw-pad-r"
      head={named.crew(id)}
      folio={folio + 1}
      problems={data.problems}
      wings={<Wings others={others} side="r" named={named} />}
    >
      <div className="fit traits">
        {traits.map((trait, i) => (
          <TraitCard key={trait.id} kind="Gift" trait={trait} rot={TRAIT_ROT[i % TRAIT_ROT.length]} />
        ))}
        {member?.wounds.map((wound) => (
          <Placard key={wound.id} className="wound" backed>
            <div className="head">
              <span className="lab terra">Wound</span>
              <h3 className="trait">{wound.name}</h3>
            </div>
            <p className="read-s" style={{ marginTop: '.2em' }}>
              {wound.cost}
            </p>
          </Placard>
        ))}
        {member?.scars.map((scar) => (
          <TraitCard key={scar.id} kind="Scar" trait={scar} rot={0.5} />
        ))}
      </div>
      <div className="carries">
        <span className="lab">Carries</span>
        <Pick
          cue="Exchange"
          label={holding === null ? 'nothing' : named.item(holding)}
          className="itemcard"
          rot={-1.2}
          busy={busy}
          before={holding === null ? undefined : <ItemPic item={holding} />}
          onOpen={reading(data) || choices.length === 0 ? null : exchange}
        >
          {holding === null ? (
            <span className="empty-t">nothing</span>
          ) : (
            <span className="in">{named.item(holding)}</span>
          )}
        </Pick>
        {item?.description ? <p className="read-s idesc">{item.description}</p> : <span />}
      </div>
      <div className="remem">
        <span className="lab">Remembers</span>
        <p className="read-s">{named.member(id)?.history}</p>
      </div>
      {picker}
    </Page>
  )
}
