import { useState } from 'react'

import type { Catalogue, NewRunRequest } from '../api/types'
import { crewArt } from '../art'
import { Spread } from '../book/Spread'
import { canBegin, CREW_SIZE, RANDOMIZE, togglePick, toNewRunRequest } from './crewPick'

interface Props {
  catalogue: Catalogue
  busy: boolean
  problems: string[]
  onBegin: (request: NewRunRequest) => void
}

/** The start of a run: pick five of the crew to walk the road, or have five drawn. */
export function CrewPickPage({ catalogue, busy, problems, onBegin }: Props) {
  const [picked, setPicked] = useState<string[]>([])
  const names = new Map(catalogue.crew.map((member) => [member.id, member.name]))

  const left = (
    <>
      <h2 className="text-2xl font-bold">Who signs on</h2>
      <ul className="grid grid-cols-2 gap-3">
        {catalogue.crew.map((member) => {
          const chosen = picked.includes(member.id)
          return (
            <li key={member.id}>
              <button
                type="button"
                onClick={() => setPicked((current) => togglePick(current, member.id))}
                aria-pressed={chosen}
                className={`flex w-full items-center gap-3 rounded border p-2 text-left ${
                  chosen ? 'border-terracotta bg-ochre/40' : 'border-far'
                }`}
              >
                {crewArt[member.id] && (
                  <img src={crewArt[member.id]} alt="" className="h-16 w-16 object-contain" />
                )}
                <span>
                  <span className="block font-bold">{member.name}</span>
                  <span className="block text-sm">{member.old_trade}</span>
                  <span className="block text-xs">
                    {member.traits.map((trait) => trait.name).join(' · ')}
                  </span>
                </span>
              </button>
            </li>
          )
        })}
      </ul>
    </>
  )

  const right = (
    <>
      <h2 className="text-2xl font-bold">The crew of five</h2>
      <p>
        {picked.length} of {CREW_SIZE} picked
        {picked.length > 0 && `: ${picked.map((id) => names.get(id) ?? id).join(', ')}`}
      </p>
      <div className="flex gap-3">
        <button
          type="button"
          disabled={busy || !canBegin(picked)}
          onClick={() => onBegin(toNewRunRequest(picked))}
          className="rounded bg-terracotta px-4 py-2 text-sand disabled:opacity-40"
        >
          Set out with these five
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => onBegin(RANDOMIZE)}
          className="rounded border border-terracotta px-4 py-2 disabled:opacity-40"
        >
          Draw five at random
        </button>
      </div>
      {problems.length > 0 && (
        <ul className="text-terracotta">
          {problems.map((problem) => (
            <li key={problem}>{problem}</li>
          ))}
        </ul>
      )}
    </>
  )

  return <Spread left={left} right={right} />
}
