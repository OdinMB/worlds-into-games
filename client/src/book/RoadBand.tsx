// The road band across the foot of the History spread while the run is on the road, above its
// tickets, as the prototype draws it (its `road(side)`, with no fork): the track, the wells
// behind in umber, the camp's fire, the next threshold's arch with its name, the wells ahead in
// sand with a tent where the caravan camps at a settlement, and the city at the end. Each page
// draws its half of the one band.

import type { RunView } from '../api/types'
import { uiArt } from '../art'
import type { Side } from './Book'
import { roadStops, type RoadStop } from './road'

const Y = 58

function Tent() {
  return (
    <svg viewBox="0 0 40 30">
      <path d="M2 28 L20 3 L38 28 Z" fill="#7C5A3C" />
      <path d="M15 28 L20 15 L25 28Z" fill="#E2B57A" />
    </svg>
  )
}

function Fire() {
  return (
    <svg viewBox="0 0 40 46">
      <path d="M5 44 L35 37 M7 37 L35 44" stroke="#3A281E" strokeWidth="4" strokeLinecap="round" />
      <path d="M20 2 C 31 14 34 23 30 33 C 27 40 13 40 10 33 C 6 23 14 18 20 2Z" fill="#B4532A" />
      <path d="M20 16 C 26 24 26 30 23 35 C 20 38 16 36 15 32 C 14 27 18 24 20 16Z" fill="#E2B57A" />
    </svg>
  )
}

function City() {
  return (
    <svg viewBox="0 0 60 40">
      <path
        d="M2 40 V18 h6 v-4 h4 v4 h6 V9 h5 v-4 h4 v4 h5 v9 h6 v-4 h4 v4 h6 v22 Z"
        fill="#3A281E"
      />
      <path d="M25 40 v-10 a5 5 0 0 1 10 0 v10Z" fill="#E2B57A" />
    </svg>
  )
}

function Settlement({ x, tent }: { x: number; tent: boolean }) {
  return (
    <>
      {tent && (
        <span className="rd-mark rd-glyph" style={{ left: `${x}%`, top: `${Y}%` }} aria-hidden="true">
          <Tent />
        </span>
      )}
      <span className="rd-lab small" style={{ left: `${x}%`, top: '70%' }}>
        settlement
      </span>
    </>
  )
}

function Stop({ stop }: { stop: RoadStop }) {
  const at = { left: `${stop.x}%`, top: `${Y}%` }
  switch (stop.kind) {
    case 'past':
    case 'ahead':
      return (
        <>
          <span className={`rd-mark well ${stop.kind}`} style={at} />
          {stop.settlement && <Settlement x={stop.x} tent />}
        </>
      )
    case 'here':
      return (
        <>
          <span className="rd-mark rd-fire" style={at} aria-hidden="true">
            <Fire />
          </span>
          <span className="rd-place rd-here" style={{ left: `${stop.x}%`, top: '88%', '--rot': '-1.5deg' }}>
            <span>
              <span className="nm">You camp here</span>
            </span>
          </span>
        </>
      )
    case 'next':
      return (
        <>
          <img className="rd-mark rd-arch" style={at} src={uiArt.arch} alt="" />
          <span className="rd-lab rd-next" style={{ left: `${stop.x}%`, top: 0 }}>
            <span className="small">next threshold</span>
            <span className="nm">{stop.name}</span>
          </span>
          {stop.settlement && <Settlement x={stop.x} tent={false} />}
        </>
      )
    case 'city':
      return (
        <>
          <span className="rd-mark rd-city" style={at} aria-hidden="true">
            <City />
          </span>
          <span className="rd-end" tabIndex={0} style={{ top: 0 }}>
            <span className="nm">the city</span>{' '}
            <span className="hint">its gates close at the new moon</span>
          </span>
        </>
      )
  }
}

export function RoadBand({ run, side }: { run: RunView; side: Side }) {
  const onSide = (x: number) => (side === 'l' ? x < 50 : x >= 50)
  const stops = roadStops(run).filter((stop) => onSide(stop.x))
  return (
    <div className="band">
      <div className={`band-in ${side}`}>
        <svg className="road-svg" viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">
          <g filter="url(#rough)">
            <path className="rd-edge" d={`M0 ${Y} H945`} />
            <path className="rd-behind" d={`M0 ${Y} H210`} />
            <path className="rd-ahead" d={`M210 ${Y} H945`} />
            <path className="rd-track" d={`M0 ${Y} H945`} />
          </g>
        </svg>
        {stops.map((stop, i) => (
          <Stop key={`${stop.kind}-${i}`} stop={stop} />
        ))}
      </div>
    </div>
  )
}
