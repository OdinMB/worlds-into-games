// The start of a run, in the book's shell with no tabs: pick five of the crew to walk the road,
// or have five drawn at random.

import { useState } from 'react'

import type { Catalogue, NewRunRequest } from '../api/types'
import { crewArt } from '../art'
import { Book, Page } from '../book/Book'
import { SetOut, Ticket } from '../book/controls'
import { Cartouche, FigBox } from '../book/paper'
import { canBegin, CREW_SIZE, RANDOMIZE, togglePick, toNewRunRequest } from './crewPick'

interface Props {
  catalogue: Catalogue
  busy: boolean
  problems: string[]
  onBegin: (request: NewRunRequest) => void
}

export function CrewPickPage({ catalogue, busy, problems, onBegin }: Props) {
  const [picked, setPicked] = useState<string[]>([])
  const members = new Map(catalogue.crew.map((member) => [member.id, member]))
  const slots = Array.from({ length: CREW_SIZE }, (_, i) => picked[i] ?? null)

  return (
    <Book>
      <div className="pages">
        <Page side="l" view="pick" head="Who Goes Through" folio={2}>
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
                  onClick={() => setPicked((current) => togglePick(current, member.id))}
                >
                  <FigBox src={crewArt[member.id]} alt="" />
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
        </Page>
        <Page
          side="r"
          view="pick"
          head="The Salt Caravan"
          folio={3}
          problems={problems}
        >
          <div className="lab sec">
            The crew of five <span className="soft">· {picked.length} of {CREW_SIZE} picked</span>
          </div>
          <ul className="picked">
            {slots.map((id, i) => {
              const member = id === null ? undefined : members.get(id)
              return (
                <li key={id ?? `empty-${i}`}>
                  {member ? (
                    <>
                      <span className="nm">{member.name}</span>
                      <span className="read-s">
                        {member.traits.map((trait) => trait.name).join(' · ')}
                      </span>
                    </>
                  ) : (
                    <>
                      <span className="nm">·</span>
                      <span className="read-s empty-t">no one yet</span>
                    </>
                  )}
                </li>
              )
            })}
          </ul>
          <div className="begin">
            <Ticket disabled={busy} onClick={() => onBegin(RANDOMIZE)}>
              Draw five at random
            </Ticket>
            <SetOut
              disabled={busy || !canBegin(picked)}
              onClick={() => onBegin(toNewRunRequest(picked))}
            >
              Set out with these five
            </SetOut>
          </div>
        </Page>
      </div>
    </Book>
  )
}
