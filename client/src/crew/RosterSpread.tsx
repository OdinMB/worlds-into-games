// The crew overview, under the Crew tab. Left: the crew's cartouche, whether tonight is a
// settlement or a wild camp, and the camp under the moon. Right: every walking member in camp-line
// order standing on a stage of their own, in their standing (a lantern beside those on a job),
// each with their status and a link to their own spread. Who stayed behind is told on History and
// at the run's end, not here.

import { crewArt, uiArt } from '../art'
import { Page } from '../book/Book'
import { campStatus, names, shapeOf } from '../book/names'
import { Cartouche, Cut, FigBox, Piece } from '../book/paper'
import { toHash } from '../book/route'
import type { PageArgs } from '../book/spread'
import { walking } from '../camp/night'

export function RosterLeft({ data }: PageArgs) {
  const { run } = data
  return (
    <Page side="l" view="roster">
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
    </Page>
  )
}

export function RosterRight({ data }: PageArgs) {
  const { run, catalogue } = data
  const named = names(catalogue)
  return (
    <Page side="r" view="roster" problems={data.problems}>
      <div className="rosterstage">
        <Piece className="floor" />
        <div className="crewline">
          {walking(run).map((member) => {
            const name = named.crew(member.member)
            const status = campStatus(run, member)
            const shape = shapeOf(run, member)
            const watching = shape === 'weary'
            return (
              <a
                key={member.member}
                className={`campfig ${watching ? 'watching' : ''}`}
                href={toHash({ kind: 'crew', id: member.member })}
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
      </div>
    </Page>
  )
}
