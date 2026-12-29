// The road band across the foot of the History spread while the run is on the road, above its
// tickets, as the prototype draws it (its `road(side)`, with no fork): the track, the wells
// behind in umber, the camp's fire, the next threshold's arch with its name, the wells ahead in
// sand, a tent at each well a resting place follows, and the city at the end. A resting place
// ahead is labelled as one; one reached is its tent alone, named only to a screen reader, since
// the wells behind sit too close together for a label and the book has no hover-only tooltip
// (ADR-0028): the camp's placard names the resting place the crew stand at (written out under
// *You camp here* on a wide book; on a compact one only to a screen reader, as the Rest spread's
// cartouche names it), and the History's visits the ones behind. Each page draws its half of the
// one band. Fire, tent, city and arch are Salt Caravan's own pictures (`pictures/book/`), and *You
// camp here* and what stands at the city are its words; a world without the pictures has a pin, a
// bench, a flag and a plain frame there.

import type { RunView } from '../api/types'
import { Picture } from '../world/Picture'
import { words } from '../world/world'
import type { Side } from './Book'
import { roadStops, type RoadStop, type Tent } from './road'

const Y = 58

/** A resting place on the road: its mark over the well it follows (none under the next
 * threshold's arch), labelled *resting place* while ahead; once reached, the mark alone, which
 * names the place to a screen reader. */
function RestingPlace({ x, tent, glyph }: { x: number; tent: Tent; glyph: boolean }) {
  const at = { left: `${x}%`, top: `${Y}%` }
  const mark = <Picture of={{ kind: 'book', id: 'rest-mark' }} />
  if (tent.name !== null) {
    return (
      <span className="rd-mark rd-glyph" style={at} role="img" aria-label={tent.name}>
        {mark}
      </span>
    )
  }
  return (
    <>
      {glyph && (
        <span className="rd-mark rd-glyph" style={at} aria-hidden="true">
          {mark}
        </span>
      )}
      <span className="rd-lab small" style={{ left: `${x}%`, top: '70%' }}>
        resting place
      </span>
    </>
  )
}

function Stop({ stop, resting }: { stop: RoadStop; resting: string | null }) {
  const at = { left: `${stop.x}%`, top: `${Y}%` }
  switch (stop.kind) {
    case 'past':
    case 'ahead':
      return (
        <>
          <span className={`rd-mark well ${stop.kind}`} style={at} />
          {stop.tent && <RestingPlace x={stop.x} tent={stop.tent} glyph />}
        </>
      )
    case 'here':
      return (
        <>
          <span className="rd-mark rd-fire" style={at} aria-hidden="true">
            <Picture of={{ kind: 'book', id: 'here-mark' }} />
          </span>
          <span
            className="rd-place rd-here"
            style={{ left: `${stop.x}%`, top: '88%', '--rot': '-1.5deg' }}
          >
            <span>
              <span className="nm">{words.here}</span>
              {resting !== null && <span className="hint">at {resting}</span>}
            </span>
          </span>
        </>
      )
    case 'next':
      return (
        <>
          <Picture of={{ kind: 'book', id: 'arch' }} className="rd-mark rd-arch" style={at} />
          <span className="rd-lab rd-next" style={{ left: `${stop.x}%`, top: 0 }}>
            <span className="small">next threshold</span>
            <span className="nm">{stop.name}</span>
          </span>
          {stop.tent && <RestingPlace x={stop.x} tent={stop.tent} glyph={false} />}
        </>
      )
    case 'city':
      return (
        <>
          <span className="rd-mark rd-city" style={at} aria-hidden="true">
            <Picture of={{ kind: 'book', id: 'end-mark' }} />
          </span>
          <span className="rd-end" tabIndex={0} style={{ top: 0 }}>
            <span className="nm">{words.end_mark}</span>
            {words.end_mark_hint !== null && (
              <>
                {' '}
                <span className="hint">{words.end_mark_hint}</span>
              </>
            )}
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
          <Stop key={`${stop.kind}-${i}`} stop={stop} resting={run.rest?.name ?? null} />
        ))}
      </div>
    </div>
  )
}
