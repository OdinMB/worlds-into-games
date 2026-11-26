// The Camp spread at the night before a threshold. Left: the camp under the moon and the walking
// crew in a line, each a link to their own spread, those on a job with a lantern. Right: the
// watch's lanterns, the two jobs as watch-job actions with their workers pinned, the lines
// carried from the road, and what is free tonight: asking what they remember, and the clue heard.
// The road band runs across the foot of both pages.

import type { JobKind, Night } from '../api/types'
import { crewArt, uiArt } from '../art'
import { Page } from '../book/Book'
import { Ticket, WatchAction, type Worker } from '../book/controls'
import { campStatus, campTitle, names, shapeOf } from '../book/names'
import { Cartouche, Cut, FigBox, Lanterns, Piece } from '../book/paper'
import { RoadBand } from '../book/RoadBand'
import { toHash } from '../book/route'
import { reading, type PageArgs } from '../book/spread'
import { usePicker } from '../book/usePicker'
import { canAsk, NIGHT_OVER, walking, workersFor } from './night'
import { crewPicture, giveJob } from './watchPicker'

function carried(night: Night): string[] {
  const lines: string[] = []
  const change = night.job_change
  if (change !== 0) {
    const count = Math.abs(change) === 1 ? 'One job' : `${Math.abs(change)} jobs`
    lines.push(`${count} ${change > 0 ? 'more' : 'fewer'} tonight, carried from the road.`)
  }
  if (night.waivers_left > 0) {
    lines.push(
      night.waivers_left === 1
        ? 'A good word waives the item for one Tend tonight.'
        : `Good words waive the item for ${night.waivers_left} Tends tonight.`,
    )
  }
  return lines
}

export function CampLeft({ data, folio }: PageArgs) {
  const { run, catalogue } = data
  const named = names(catalogue)
  return (
    <Page side="l" view="camp" head="The Night Watch" folio={folio}>
      <Cartouche>
        <h2 className="title" tabIndex={-1} data-start>
          {campTitle(run)}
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
        <div className="lab sec">The crew</div>
        <div className="crewline">
          {walking(run).map((member) => {
            const name = named.crew(member.member)
            const status = campStatus(run, member)
            const watching = shapeOf(run, member) === 'weary'
            return (
              <a
                key={member.member}
                className={`campfig ${watching ? 'watching' : ''}`}
                href={toHash({ kind: 'crew', id: member.member })}
                aria-label={`${name}, ${status.filter(Boolean).join(', ')}`}
              >
                <FigBox src={crewArt[member.member]} alt="" shape={shapeOf(run, member)} />
                {watching && <Cut src={uiArt.lantern} className="lantern" />}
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
      <div className="band-space" />
      <RoadBand run={run} side="l" />
    </Page>
  )
}

const JOBS: { kind: JobKind; title: string }[] = [
  { kind: 'scout', title: 'Scout' },
  { kind: 'tend', title: 'Tend' },
]

export function CampRight({ data, actions, folio }: PageArgs) {
  const { run, catalogue, busy } = data
  const { night } = run
  const named = names(catalogue)
  const { toggle, open, picker } = usePicker()
  const still = reading(data)
  const workers = (kind: JobKind): Worker[] =>
    night.jobs
      .filter((job) => job.kind === kind)
      .map((job) => ({ name: named.crew(job.member), picture: crewArt[job.member] }))
  const describe: Record<JobKind, string> = {
    scout: `Turn one part of ${run.next.challenge.name} face-up.`,
    tend: 'Turn a wound into a scar. Costs an item too.',
  }
  const asking = canAsk(run) && !still

  function ask(anchor: HTMLElement) {
    const members = walking(run)
    toggle(anchor, {
      title: 'Choose who',
      options: members.map((member) => ({
        key: member.member,
        label: named.crew(member.member),
        sub: named.member(member.member)?.old_trade,
        picture: crewPicture(member.member),
      })),
      onChoose: (index) => void actions.ask(members[index].member),
    })
  }

  return (
    <Page side="r" view="camp" head={campTitle(run)} folio={folio + 1} problems={data.problems}>
      <div className="watch">
        <div className="lab sec">
          Tonight’s watch{' '}
          <span className="soft">
            · {night.slots} {night.slots === 1 ? 'slot' : 'slots'}
          </span>
        </div>
        <Lanterns slots={night.slots} left={night.jobs_left} />
      </div>
      <div className="lab sec" style={{ marginTop: 'calc(var(--bh) * 1.8)' }}>
        Jobs
      </div>
      <div className="jobs">
        {JOBS.map(({ kind, title }) => {
          const on = workers(kind)
          return (
            <div key={kind} className={`job ${on.length ? 'taken' : ''}`} style={{ '--wkn': on.length || 1 }}>
              <WatchAction
                title={title}
                cost="spends a watch job"
                workers={on}
                disabled={still || workersFor(run, kind).length === 0}
                busy={busy}
                onClick={(anchor) =>
                  giveJob({ toggle, open }, anchor, run, named, kind, (request) => {
                    void actions.job(request)
                  })
                }
              />
              <p className="jd">{describe[kind]}</p>
            </div>
          )
        })}
      </div>
      {night.closed && <p className="night-over">{NIGHT_OVER}</p>}
      {carried(night).length > 0 && (
        <div className="carried">
          {carried(night).map((line) => (
            <p key={line}>{line}</p>
          ))}
        </div>
      )}
      <div className="free">
        {!still && (
          <>
            Free tonight: swap items
            {asking && (
              <>
                {' · '}
                <Ticket disabled={busy} onClick={ask}>
                  Ask what they remember
                </Ticket>
              </>
            )}
          </>
        )}
        {run.next.clues.map((clue) => (
          <span key={clue.wording} className="clue">
            {named.crew(clue.member)} remembers: “{clue.wording}”
          </span>
        ))}
        {!still && !asking && night.asked === null && !night.closed && (
          <span className="clue">Nothing is left to ask about.</span>
        )}
      </div>
      <div className="band-space" />
      <RoadBand run={run} side="r" />
      {picker}
    </Page>
  )
}
