// What the book shows of a thing its world has no picture of: a cut-paper drawing of that kind of thing,
// plain enough for any world and drawn like the book's own pictures, in the size those are made in
// (ADR-0061). A member of the crew is one of three figures by their place in the roster, with their
// initial, so that no two beside each other there look alike.

import type { ReactNode } from 'react'

import { Sheet, Snip, Strip, type Light, type Paper } from './cutPaper'
import type { PictureProps } from './Picture'
import type { BookPicture, PictureRef } from './pictures'
import { catalogue } from './world'

/** A round outline. */
function round(x: number, y: number, r: number): string {
  const k = r * 0.55
  return (
    `M${x} ${y - r} C ${x + k} ${y - r} ${x + r} ${y - k} ${x + r} ${y} C ${x + r} ${y + k} ${x + k} ${y + r} ${x} ${y + r} ` +
    `C ${x - k} ${y + r} ${x - r} ${y + k} ${x - r} ${y} C ${x - r} ${y - k} ${x - k} ${y - r} ${x} ${y - r}Z`
  )
}

/** A piece on both sides, turned about the middle of a drawing `width` wide. */
function Both({ width, children }: { width: number; children: ReactNode }) {
  return (
    <>
      {children}
      <g transform={`translate(${width} 0) scale(-1 1)`}>{children}</g>
    </>
  )
}

const HEAD = 'M428 228 C 424 138 602 138 598 228 C 602 302 562 356 513 358 C 464 356 424 302 428 228Z'
const NECK = 'M468 318 L 558 318 L 570 440 L 456 440Z'
const SHOE = 'M412 1385 L 500 1385 L 502 1452 L 366 1452 C 364 1418 394 1408 412 1385Z'

/** In a long coat, a scarf at the neck. */
function InACoat() {
  return (
    <>
      <Both width={1024}>
        <Sheet d="M418 1060 L 508 1060 L 500 1405 L 412 1405Z" paper="mid" light="dim" />
        <Sheet d={SHOE} paper="umber" light="dim" />
        <Sheet d="M262 838 L 342 856 C 344 912 324 938 298 934 C 268 928 254 890 262 838Z" paper="mid" light="lit" />
        <Sheet d="M356 436 C 302 520 266 680 256 850 L 348 872 C 358 740 386 640 420 560Z" paper="umber" light="lit" />
      </Both>
      <Sheet d={NECK} paper="mid" />
      <Sheet
        d="M440 400 C 392 410 354 424 346 452 C 362 600 374 700 360 800 C 334 950 300 1080 288 1205 L 512 1218 L 738 1200 C 726 1080 692 950 666 800 C 654 700 666 600 680 452 C 672 424 634 410 586 400Z"
        paper="umber"
      />
      <Sheet d="M462 398 L 564 398 L 516 580Z" paper="sky" />
      <Sheet d="M516 580 L 586 398 L 636 414 L 604 560 L 610 800 L 668 1196 L 492 1212 L 506 800Z" paper="umber" light="lit" />
      <Sheet d="M358 770 L 512 782 L 668 766 L 674 818 L 512 836 L 354 822Z" paper="ochre" light="dim" />
      <Sheet d="M424 400 C 470 446 556 446 602 398 L 616 452 C 566 502 462 502 412 456Z" paper="terra" />
      <Sheet d="M560 470 L 622 452 L 664 660 L 640 646 L 622 668 L 604 648 L 588 666Z" paper="terra" light="lit" />
      <Sheet d={HEAD} paper="mid" light="lit" />
      <Sheet
        d="M416 262 C 380 130 480 84 560 106 C 632 116 640 196 610 262 C 604 214 580 190 540 198 C 494 204 440 188 416 262Z"
        paper="umber"
      />
    </>
  )
}

/** Broad, in a short jacket and a cap, hands on the hips. */
function InAJacket() {
  return (
    <>
      <Both width={1024}>
        <Sheet
          d="M392 830 L 518 830 L 508 1120 L 502 1405 L 392 1405 C 390 1200 380 1000 392 830Z"
          paper="umber"
        />
        <Sheet d={SHOE} paper="umber" light="dim" />
        <Sheet
          d="M330 452 C 268 550 200 640 184 720 C 236 792 306 836 384 862 L 402 786 C 350 756 306 730 292 706 C 318 650 356 606 392 566Z"
          paper="mid"
          light="dim"
        />
      </Both>
      <Sheet d={NECK} paper="far" light="dim" />
      <Sheet
        d="M432 402 C 362 412 322 438 314 482 C 334 600 350 700 348 874 L 512 886 L 678 872 C 678 700 692 600 712 482 C 704 438 662 412 592 402Z"
        paper="mid"
      />
      <Sheet d="M456 400 L 570 400 L 552 880 L 474 880Z" paper="kraft" />
      <Both width={1024}>
        <Sheet d="M432 400 L 470 402 L 494 556 L 482 882 L 446 882 L 420 560 L 392 418Z" paper="mid" light="lit" />
      </Both>
      <Sheet d="M344 846 L 478 854 L 478 902 L 340 896Z" paper="umber" light="lit" />
      <Sheet d="M548 854 L 680 844 L 686 892 L 550 902Z" paper="umber" light="lit" />
      <Sheet d={HEAD} paper="far" />
      <Sheet d="M410 214 C 404 92 616 88 616 210 C 560 176 470 178 410 214Z" paper="terra" />
      <Sheet d="M404 208 C 470 172 566 170 668 214 C 640 240 560 214 512 216 C 468 216 430 224 406 236Z" paper="umber" />
    </>
  )
}

/** In a cloak to the ankles, the hair up. */
function InACloak() {
  return (
    <>
      <Both width={1024}>
        <Sheet d={SHOE} paper="umber" light="dim" />
      </Both>
      <Sheet d="M340 1150 L 688 1150 L 724 1392 C 610 1414 420 1412 302 1394Z" paper="umber" />
      <Sheet
        d="M448 398 C 376 424 336 530 318 690 C 298 890 262 1090 240 1262 C 330 1290 690 1296 786 1258 C 764 1090 726 890 706 690 C 688 530 648 424 578 398Z"
        paper="far"
      />
      <Sheet d="M494 470 L 532 470 L 566 900 L 606 1286 L 424 1286 L 462 900Z" paper="umber" light="lit" />
      <Sheet d="M494 470 L 420 440 C 380 540 372 700 350 880 L 316 1276 L 440 1284 L 470 900Z" paper="far" light="lit" />
      <Sheet d="M532 470 L 606 440 C 646 540 654 700 676 880 L 716 1272 L 588 1284 L 558 900Z" paper="far" light="dim" />
      <Sheet d={NECK} paper="mid" />
      <Sheet
        d="M410 424 C 440 384 470 400 513 432 C 556 400 586 384 616 424 C 638 484 570 520 513 520 C 456 520 388 484 410 424Z"
        paper="ochre"
      />
      <Sheet d={round(513, 112, 54)} paper="soot" light="lit" />
      <Sheet d={HEAD} paper="mid" />
      <Sheet
        d="M412 318 C 376 156 470 116 513 116 C 560 116 650 156 614 318 C 606 340 598 350 588 354 C 606 256 574 208 513 204 C 452 208 420 256 438 354 C 428 350 420 340 412 318Z"
        paper="soot"
        light="lit"
      />
    </>
  )
}

const FIGURES = [
  { Figure: InACoat, y: 652 },
  { Figure: InAJacket, y: 640 },
  { Figure: InACloak, y: 668 },
] as const

function Member({ id }: { id: string }) {
  const place = catalogue.crew.findIndex((member) => member.id === id)
  const name = catalogue.crew[place]?.name ?? id
  const { Figure, y } = FIGURES[Math.max(0, place) % FIGURES.length]
  return (
    <>
      <Sheet
        d="M120 1452 C 280 1402 420 1420 520 1404 C 660 1416 800 1400 908 1454 C 860 1506 700 1492 560 1510 C 400 1500 230 1514 120 1452Z"
        paper="far"
        light="dim"
      />
      <Figure />
      <Sheet d={round(513, y, 86)} paper="pale" />
      <text
        x="515"
        y={y + 44}
        textAnchor="middle"
        style={{ fill: 'var(--umber)', font: "130px 'IM Fell English SC', Georgia, serif" }}
      >
        {name.slice(0, 1).toUpperCase()}
      </text>
    </>
  )
}

function Bundle() {
  return (
    <>
      <Sheet d="M348 420 C 262 270 396 170 520 330 L 540 440Z" paper="kraft" light="lit" />
      <Sheet d="M676 420 C 762 270 628 170 504 330 L 484 440Z" paper="sky" />
      <Sheet d="M226 880 C 100 717 140 470 348 408 L 676 408 C 884 470 924 717 798 880 C 640 908 400 908 226 880Z" paper="ochre" />
      <Sheet d="M676 408 C 884 470 924 717 798 880 L 622 898 C 742 760 728 560 596 416Z" paper="ochre" light="dim" />
      <Sheet d="M348 408 L 428 412 C 330 520 300 660 330 780 C 250 700 236 520 348 408Z" paper="ochre" light="lit" />
      <Strip d="M322 424 Q 512 516 702 424" paper="terra" width={58} />
      <Strip d="M498 470 L 410 650" paper="terra" width={44} />
      <Strip d="M540 470 L 628 632" paper="terra" width={44} />
      <Sheet d={round(518, 470, 46)} paper="terra" light="lit" />
    </>
  )
}

/** The corners of a star, out and in by turns, from its top. */
function starCorners(outer: number, inner: number): [number, number][] {
  return Array.from({ length: 10 }, (_, i) => {
    const turn = (Math.PI * i) / 5 - Math.PI / 2
    const r = i % 2 === 0 ? outer : inner
    return [Math.round(512 + r * Math.cos(turn)), Math.round(544 + r * Math.sin(turn))]
  })
}

function Star() {
  const back = starCorners(500, 238)
  const front = starCorners(420, 178)
  return (
    <>
      <Sheet d={`M${back.map(([x, y]) => `${x} ${y}`).join(' L ')} L ${back[0].join(' ')}Z`} paper="umber" light="lit" />
      {/* folded down each ray, one half of it in the light */}
      {front.map(([x, y], i) => {
        const [nextX, nextY] = front[(i + 1) % front.length]
        return (
          <Sheet key={i} d={`M512 544 L ${x} ${y} L ${nextX} ${nextY} L 512 544Z`} paper="ochre" light={i % 2 === 0 ? 'dim' : 'lit'} lift={4} />
        )
      })}
      <Sheet d={round(512, 544, 62)} paper="terra" />
    </>
  )
}

function Bowl() {
  return (
    <>
      <Sheet d="M372 820 L 652 820 L 704 912 L 320 912Z" paper="umber" />
      <Sheet d="M112 452 C 128 700 300 862 512 862 C 724 862 896 700 912 452Z" paper="mid" />
      <Sheet d="M912 452 C 896 700 724 862 512 862 C 690 800 790 640 800 470Z" paper="mid" light="dim" />
      <Sheet d="M146 598 C 300 706 724 706 878 598 L 856 672 C 700 772 324 772 168 672Z" paper="terra" />
      <Sheet d="M84 448 C 84 346 940 346 940 448 C 940 550 84 550 84 448Z" paper="far" />
      <Sheet d="M146 446 C 146 374 878 374 878 446 C 878 518 146 518 146 446Z" paper="umber" />
      <Sheet d="M206 462 C 330 398 694 398 818 462 C 700 512 324 512 206 462Z" paper="pale" />
    </>
  )
}

/** Two cords, each looped through the other. */
function Knot() {
  const bend = 'C 724 330 754 420 754 520 C 754 620 724 710 594 710'
  return (
    <>
      <Strip d={`M70 470 L 264 470 C 404 470 464 330 594 330 ${bend} C 464 710 404 570 264 570 L 70 570`} paper="ochre" width={88} />
      <Strip
        d="M954 470 L 760 470 C 620 470 560 330 430 330 C 300 330 270 420 270 520 C 270 620 300 710 430 710 C 560 710 620 570 760 570 L 954 570"
        paper="mid"
        width={88}
        lift={14}
      />
      {/* the bend again, over the other cord */}
      <Strip d="M697 360 C 741 394 754 455 754 520 C 754 585 741 646 697 680" paper="ochre" width={88} lift={14} />
      <Both width={1024}>
        <Sheet d="M92 412 L 140 412 L 140 630 L 92 630Z" paper="terra" />
      </Both>
    </>
  )
}

const GROUND = 'M46 900 C 260 838 560 862 768 846 C 1010 862 1290 836 1492 902 C 1500 958 1300 990 1090 976 C 800 1010 500 992 310 984 C 130 984 30 956 46 900Z'

function Doorway() {
  return (
    <>
      <Sheet
        d="M130 880 C 70 700 150 470 250 340 C 360 180 560 130 770 116 C 990 124 1190 180 1300 330 C 1410 470 1470 700 1400 884Z"
        paper="kraft"
      />
      <Sheet
        d="M226 890 C 190 660 250 440 340 340 C 460 214 640 230 770 214 C 930 226 1090 216 1200 340 C 1300 450 1346 660 1310 890Z"
        paper="far"
      />
      {['M300 560 L 408 548 L 414 612 L 296 620Z', 'M352 402 L 452 380 L 456 446 L 344 460Z', 'M1112 470 L 1220 486 L 1228 548 L 1110 538Z', 'M1150 660 L 1262 664 L 1264 730 L 1146 724Z', 'M1080 340 L 1168 368 L 1160 424 L 1078 402Z'].map(
        (d) => (
          <Sheet key={d} d={d} paper="far" light="dim" lift={5} />
        ),
      )}
      <Sheet d={GROUND} paper="umber" />
      <Sheet d="M520 892 L 520 296 L 1016 296 L 1016 892Z" paper="umber" />
      <Sheet d="M574 888 L 574 348 L 962 348 L 962 888Z" paper="ochre" lift={3} />
      <Sheet d="M628 888 L 628 410 L 962 410 L 962 888Z" paper="sky" lift={4} />
      <Sheet d="M700 888 L 700 486 L 962 486 L 962 888Z" paper="pale" lift={4} />
      <Sheet d="M574 884 L 962 884 L 1092 978 C 900 998 700 996 500 984Z" paper="sky" lift={4} />
      <Sheet d="M474 236 L 1062 236 L 1074 322 L 462 322Z" paper="umber" light="lit" />
      {/* the door, standing open towards us */}
      <Sheet d="M962 346 L 1126 402 L 1126 968 L 962 890Z" paper="mid" lift={14} />
      <Sheet d="M1008 398 L 1022 402 L 1022 880 L 1008 874Z" paper="mid" light="dim" lift={2} />
      <Sheet d="M1066 416 L 1080 420 L 1080 908 L 1066 902Z" paper="mid" light="dim" lift={2} />
      <Sheet d={round(992, 652, 20)} paper="terra" />
    </>
  )
}

const STOOL = {
  legs: ['M196 736 L 246 736 L 226 934 L 178 934Z', 'M318 736 L 368 736 L 388 934 L 340 934Z'],
  seat: 'M158 692 L 406 692 L 420 748 L 146 748Z',
}

function Table() {
  return (
    <>
      <Sheet
        d="M84 846 C 30 660 110 440 290 330 C 470 226 640 250 800 196 C 1000 150 1290 270 1410 470 C 1500 640 1490 760 1452 848Z"
        paper="kraft"
      />
      <Sheet
        d="M70 866 C 60 740 170 640 330 630 C 520 560 700 640 880 600 C 1080 540 1320 600 1430 700 C 1484 760 1480 820 1462 868Z"
        paper="far"
      />
      <Sheet d={GROUND} paper="umber" />
      <Sheet d={round(768, 420, 196)} paper="sky" lift={4} />
      <Sheet d={round(768, 420, 132)} paper="pale" lift={4} />
      <Both width={1536}>
        <Sheet d="M470 606 L 552 606 L 526 916 L 452 916Z" paper="umber" light="lit" />
        {STOOL.legs.map((d) => (
          <Sheet key={d} d={d} paper="mid" light="dim" />
        ))}
        <Sheet d={STOOL.seat} paper="mid" light="lit" />
      </Both>
      <Sheet d="M396 566 L 1140 566 L 1176 640 L 360 640Z" paper="mid" />
      <Sheet
        d="M642 562 L 894 562 L 912 764 L 870 738 L 832 768 L 790 740 L 748 768 L 706 740 L 666 768 L 624 742Z"
        paper="terra"
      />
      <Strip d="M730 330 C 730 262 806 262 806 330" paper="umber" width={18} />
      <Sheet d="M706 392 C 682 440 688 508 706 548 L 830 548 C 848 508 854 440 830 392Z" paper="ochre" />
      <Sheet d="M768 414 C 806 458 802 508 768 526 C 734 508 730 458 768 414Z" paper="pale" lift={4} />
      <Sheet d="M736 322 L 800 322 L 846 398 L 690 398Z" paper="umber" />
      <Sheet d="M696 540 L 840 540 L 858 578 L 678 578Z" paper="umber" />
      <Sheet d="M470 510 L 602 510 C 596 582 476 582 470 510Z" paper="sky" />
      <Sheet d="M956 494 L 1042 494 L 1032 578 L 966 578Z" paper="far" light="lit" />
    </>
  )
}

/** The frame of the stage: two posts and a lintel, open over the scene. */
function Frame() {
  return (
    <>
      <Both width={1536}>
        <Sheet d="M196 176 L 372 176 L 372 960 L 180 960Z" paper="sky" />
        <Sheet d="M214 196 L 350 196 L 350 960 L 200 960Z" paper="far" />
        <Sheet d="M322 290 L 374 330 L 372 964 L 322 964Z" paper="ochre" />
        <Sheet d="M236 210 L 330 210 L 330 962 L 230 962Z" paper="umber" />
        <Sheet d="M184 902 L 366 902 L 384 968 L 168 968Z" paper="mid" />
        <Sheet d="M140 956 L 402 956 L 404 1010 L 136 1010Z" paper="umber" />
      </Both>
      <Sheet d="M128 74 L 768 58 L 1408 74 L 1424 230 L 112 230Z" paper="sky" />
      <Sheet d="M150 98 L 768 84 L 1386 98 L 1398 236 L 138 236Z" paper="far" />
      <Sheet d="M322 270 L 1214 270 L 1214 326 L 322 326Z" paper="ochre" />
      <Sheet d="M160 158 L 1376 158 L 1384 284 L 152 284Z" paper="umber" />
      <Both width={1536}>
        <Sheet d="M326 470 L 326 392 L 440 280 L 520 280Z" paper="mid" />
        <Sheet d={round(282, 222, 30)} paper="terra" />
      </Both>
      <Sheet d={round(768, 222, 30)} paper="terra" />
    </>
  )
}

/** Someone walking to the right, their feet on y 700, `carries` a pack, a scarf or a staff. */
function Walker({ paper, light = null, carries }: { paper: Paper; light?: Light; carries: 'pack' | 'scarf' | 'staff' }) {
  return (
    <>
      <Sheet d="M150 420 L 236 420 L 196 560 L 122 668 L 128 700 L 60 668 L 116 552Z" paper={paper} light="dim" />
      <Sheet d="M186 420 L 276 420 L 300 556 L 296 660 L 350 696 L 252 700 L 236 562Z" paper={paper} light={light} />
      <Sheet d="M154 158 C 112 250 104 370 92 470 L 312 462 C 306 340 296 240 272 166 C 240 138 184 138 154 158Z" paper={paper} light={light} />
      <Sheet d="M176 94 C 170 20 276 14 280 82 L 296 104 L 280 114 C 276 154 206 160 192 132Z" paper="mid" light="lit" />
      <Sheet d="M168 108 C 146 24 226 -2 264 20 C 284 34 288 56 280 70 C 246 56 222 70 214 112 L 194 136Z" paper="soot" light="lit" />
      {carries === 'pack' && <Sheet d="M168 172 C 60 150 20 300 74 372 C 104 392 140 384 158 366Z" paper="ochre" />}
      {carries === 'scarf' && <Sheet d="M176 140 C 210 168 250 166 280 142 L 284 178 C 240 204 180 198 150 170 L 84 246 L 66 214Z" paper="terra" />}
      {carries === 'staff' && <Strip d="M352 190 L 372 700" paper="umber" width={18} />}
      <Sheet d="M194 188 C 206 270 252 330 340 344 L 352 304 C 296 292 262 250 252 186Z" paper={paper} light={light ?? 'lit'} />
    </>
  )
}

/** The three of them on their way, over a stretch of land `width` wide. */
function OnTheirWay({ width, at, scale }: { width: number; at: readonly [number, number, number]; scale: number }) {
  const w = (share: number) => Math.round(width * share)
  // a walker’s feet are on their y 700
  const placed = (x: number) => `translate(${x} ${846 - 700 * scale}) scale(${scale})`
  return (
    <>
      <Sheet
        d={`M${w(0.05)} 640 C ${w(0.04)} 380 ${w(0.16)} 250 ${w(0.3)} 236 C ${w(0.42)} 190 ${w(0.52)} 290 ${w(0.62)} 262 C ${w(0.78)} 210 ${w(0.95)} 330 ${w(0.96)} 640Z`}
        paper="sky"
      />
      <Sheet
        d={`M${w(0.04)} 830 C ${w(0.02)} 590 ${w(0.12)} 420 ${w(0.26)} 440 C ${w(0.42)} 380 ${w(0.56)} 500 ${w(0.7)} 420 C ${w(0.86)} 380 ${w(0.97)} 520 ${w(0.95)} 830Z`}
        paper="ochre"
      />
      <Sheet
        d={`M${w(0.02)} 860 C ${w(0.03)} 700 ${w(0.2)} 640 ${w(0.36)} 660 C ${w(0.56)} 610 ${w(0.76)} 690 ${w(0.96)} 640 L ${w(0.965)} 860Z`}
        paper="far"
      />
      <Sheet
        d={`M${w(0.02)} 836 C ${w(0.3)} 800 ${w(0.66)} 822 ${w(0.98)} 806 C ${w(0.99)} 880 ${w(0.86)} 920 ${w(0.7)} 906 C ${w(0.46)} 946 ${w(0.2)} 926 ${w(0.1)} 922 C ${w(0.03)} 910 ${w(0.01)} 880 ${w(0.02)} 836Z`}
        paper="umber"
      />
      <g transform={placed(at[0])}>
        <Walker paper="umber" light="lit" carries="pack" />
      </g>
      <g transform={placed(at[1])}>
        <Walker paper="mid" carries="scarf" />
      </g>
      <g transform={placed(at[2])}>
        <Walker paper="umber" carries="staff" />
      </g>
    </>
  )
}

/** A disc of lit paper on a dark one, hung by its loop. */
function Token() {
  return (
    <>
      <Strip d="M452 176 C 440 60 584 60 572 176" paper="umber" width={36} />
      <Sheet d={round(512, 560, 420)} paper="umber" />
      <Sheet d={round(512, 560, 346)} paper="ochre" />
      <Sheet d={round(512, 560, 232)} paper="sky" />
      <Sheet d={round(512, 560, 140)} paper="pale" />
      <Sheet d={round(512, 176, 40)} paper="terra" />
    </>
  )
}

// The three small marks on the road's band.

function Pin() {
  return (
    <>
      <Snip d="M7 41 C 13 37 27 37 33 41 C 27 46 13 46 7 41Z" paper="umber" />
      <Snip d="M20 1 C 32 1 37 10 35 19 C 33 28 25 33 20 42 C 15 33 7 28 5 19 C 3 10 8 1 20 1Z" paper="terra" />
      <Snip d="M20 10 C 25 10 28 13 28 17 C 28 22 25 25 20 25 C 15 25 12 22 12 17 C 12 13 15 10 20 10Z" paper="sky" />
    </>
  )
}

function Bench() {
  return (
    <>
      <Snip d="M7 5 L 11 5 L 11 28 L 6 28Z M29 5 L 33 5 L 34 28 L 29 28Z" paper="umber" />
      <Snip d="M4 3 L 36 2 L 36 8 L 4 9Z" paper="ochre" />
      <Snip d="M2 15 L 38 14 L 39 20 L 1 20Z" paper="mid" />
    </>
  )
}

function Flag() {
  return (
    <>
      <Snip d="M4 40 C 14 32 46 32 56 40Z" paper="umber" />
      <Snip d="M18 1 L 23 1 L 24 37 L 18 37Z" paper="umber" />
      <Snip d="M23 3 L 53 9 L 43 15 L 53 21 L 23 24Z" paper="terra" />
    </>
  )
}

/** How a drawing lies in its place: how large it is drawn, in its own units, and what. */
interface Drawing {
  size: readonly [number, number]
  drawn: ReactNode
}

const SCENE = [1536, 1024] as const
const EMBLEM = [1024, 1024] as const

const OF_THE_BOOK: Readonly<Record<BookPicture, Drawing>> = {
  camp: { size: SCENE, drawn: <Table /> },
  company: { size: [3072, 1024], drawn: <OnTheirWay width={3072} at={[640, 1330, 2020]} scale={0.94} /> },
  arch: { size: SCENE, drawn: <Frame /> },
  token: { size: EMBLEM, drawn: <Token /> },
  'set-out': { size: SCENE, drawn: <OnTheirWay width={1536} at={[180, 590, 1000]} scale={0.84} /> },
  'here-mark': { size: [40, 46], drawn: <Pin /> },
  'rest-mark': { size: [40, 30], drawn: <Bench /> },
  'end-mark': { size: [60, 40], drawn: <Flag /> },
}

function drawingOf(of: PictureRef): Drawing {
  switch (of.kind) {
    case 'crew':
      return { size: [1024, 1536], drawn: <Member id={of.id} /> }
    case 'item':
      return { size: EMBLEM, drawn: <Bundle /> }
    case 'gift':
      return { size: EMBLEM, drawn: <Star /> }
    case 'rite':
      return { size: EMBLEM, drawn: <Bowl /> }
    case 'custom':
      return { size: EMBLEM, drawn: <Knot /> }
    case 'challenge':
      return { size: SCENE, drawn: <Doorway /> }
    case 'place':
      return { size: SCENE, drawn: <Table /> }
    case 'book':
      return OF_THE_BOOK[of.id]
  }
}

/** The drawing that stands for a thing without a picture. It has its proportions and no size, which the
 * place it is shown in gives it. */
export function StandIn({ of, alt = '', className, style }: PictureProps) {
  const { size, drawn } = drawingOf(of)
  const said = alt === '' ? ({ 'aria-hidden': true } as const) : ({ role: 'img', 'aria-label': alt } as const)
  return (
    <svg className={className} style={style} viewBox={`0 0 ${size[0]} ${size[1]}`} {...said}>
      {drawn}
    </svg>
  )
}
