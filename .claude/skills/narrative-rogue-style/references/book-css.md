# Paper Proscenium: CSS and motion excerpts

Excerpts from `prototypes/wings.html`, the approved design. When this file and the prototype
disagree, the prototype wins; find each block there by the banner comment named in its heading.

## Tokens, textures and book units (`:root`, "the book")

```css
:root{
  --umber:#3A281E; --mid:#7C5A3C; --far:#B08A5E; --sky:#EFDDBC; --ochre:#E2B57A;
  --terra:#B4532A; --kraft:#DCC39A; --soot:#2C1F16; --sage:#6F6B3C; --pale:#F4E8CC;
  /* grain: fractal noise, baseFrequency .85, 2 octaves, warm brown at low alpha */
  /* fibre: fractal noise stretched horizontally, baseFrequency .006 .22, 3 octaves, pale streaks */
  --ratio:1.6;
  --top:clamp(40px, 6.4vh, 64px);
  --bw:min(calc(100vw - 40px), calc((100svh - var(--top) - 26px) * var(--ratio)), 1320px);
}
@media (orientation: landscape) and (max-height: 540px){   /* phone held sideways */
  :root{ --ratio:2.1; --top:32px; --bw:min(calc(100vw - 28px), calc((100svh - var(--top) - 14px) * var(--ratio)), 1320px); }
}
body{ background-color:#E4CFA9; background-image:var(--grain); color:var(--soot);
  font-family:'IM Fell English', 'Iowan Old Style', Georgia, serif; }
.book{ width:var(--bw); aspect-ratio:var(--ratio); container-type:inline-size; container-name:book; }
.bk{ --bu:1cqw; --bh:calc(1cqw / var(--ratio)); perspective:calc(var(--bu) * 240); }
.paper{ background-color:var(--kraft); background-image:var(--fibre), var(--grain); }
```

The full data-URI SVGs for `--grain` and `--fibre` are in the prototype's `:root`.

Shadows on the page: `--sh: .22bu .34bu .3bu rgba(44,31,22,.38)`, lifted
`--sh-lift: .45bu .7bu .55bu rgba(44,31,22,.42)`, always as `filter: drop-shadow()` so they follow
the deckled outline.

## Cut-out filter (the `#cut` SVG filter)

```html
<filter id="cut" color-interpolation-filters="sRGB" x="-2%" y="-2%" width="104%" height="104%">
  <feComponentTransfer><feFuncA type="linear" slope="3.5" intercept="-2.3"/></feComponentTransfer>
</filter>
```
```css
.cut{ position:absolute; display:block; pointer-events:none; user-select:none; filter:url(#cut) drop-shadow(var(--sh)); }
```

## Deckled shapes ("Deckled cut-paper outlines" script in `<head>`)

A Park-Miller generator (`s = s * 16807 % 2147483647`) seeded per shape writes polygons into
`--dk-<name>` on `:root` once at load. Seeds and parameters, for reuse:

| Name | Generator | Use |
|---|---|---|
| `page-l`, `page-r` | `rect(11|12, [.9, 0|1, .9, 1|0], 56, 64)` | pages, outer edge deckled, spine edge straight |
| `pa`, `pb`, `pc` | `rect(21..23, ...)` | placards (three variants) |
| `card` | `rect(24, [1.3, 1.6, 1.3, 1.6], 26, 26)` | crew cards |
| `chip`, `chip2` | `rect(25|26, [7, 2.2, 7, 2.2], 14, 4)` | chips, cue tags |
| `pk` | `rect(27, ...)` | picker |
| `tab` | `rect(28, [5, 4, 0, 4], 10, 5)` | bookmark tabs |
| `wa`, `wa2` | `rect(29|30, ...)` | watch-job frame, inner |
| `torn` | `rect(35, [6, 2, 6, 2], 36, 12)` | bad and grave consequences |
| `cart` | `band(31, 3.5, 40, 'point', 'point', 6)` | title cartouche |
| `ticket` | `band(32, 3.5, 24, 'notch', 'point', 10)` | plain button |
| `ribbon` | `band(33, 4, 30, 'notch', 'notch', 5)` | lit custom ribbon |
| `niche` | `arch(34, .6, 40)` | empty slot, Set out, worker frame |
| `wing-a`, `wing-b` (+ `r`) | `curtain(36..39, swag)` | curtain swags |
| `leg-l`, `leg-r` | `curtain(40|41, leg)` | stage-wings curtain legs |
| `dune-a`, `dune-b`, `floor`, `pool` | `ridge`, `rect`, `blob` | stage set pieces |

## Placard ("pasted placards")

```css
.placard{ position:relative; z-index:7; filter:drop-shadow(var(--sh)); rotate:var(--rot, 0deg); }
.placard > .pp{ clip-path:var(--dk, var(--dk-pa)); background-color:var(--pbg, var(--sky));
  background-image:var(--fibre), var(--grain); padding:calc(var(--bh) * 1.7) calc(var(--bu) * 1.8); }
.placard.backed::before{ content:''; position:absolute; z-index:-1; inset:calc(var(--bu) * -.4) calc(var(--bu) * -.45);
  clip-path:var(--dk-pb); background:var(--back, var(--umber)) var(--grain); rotate:var(--brot, 1.2deg); }
```

## The clickable chip ("the clickable affordance: pinned paper tab")

```css
.pick{ cursor:pointer; rotate:var(--rot, 0deg); filter:drop-shadow(var(--sh));
  transition:translate .16s ease, filter .16s ease; font-size:clamp(13px, calc(var(--bu) * 1.35), 20px); line-height:1.15; }
.pick:hover{ translate:0 -2px; filter:drop-shadow(var(--sh-lift)); z-index:20; }
.pick:focus-visible{ outline:2px dashed var(--terra); outline-offset:3px; z-index:20; }
.chip > .pp{ display:block; clip-path:var(--dk-chip); background-color:var(--pbg, var(--sky));
  background-image:var(--fibre), var(--grain); padding:.42em 1.55em .46em .95em; }
.pin{ position:absolute; left:.3em; top:-.2em; width:.62em; height:.62em; border-radius:50%;
  background:radial-gradient(circle at 36% 32%, #F6E2B8 0 13%, #C99A55 36%, #7A4E26 80%);
  box-shadow:0 .07em .12em rgba(30,18,8,.55); }
.chev{ position:absolute; right:.5em; top:50%; width:.66em; height:.46em; translate:0 -40%;
  background:var(--terra); clip-path:polygon(0 0, 50% 56%, 100% 0, 100% 44%, 50% 100%, 0 44%); }
.pick::after{ content:attr(data-cue); position:absolute; right:-.3em; bottom:calc(100% + .15em);
  opacity:0; translate:0 3px; transition:opacity .14s ease, translate .14s ease;
  font:italic 400 13px/1 'IM Fell English', Georgia, serif; color:var(--sky);
  background:var(--umber) var(--grain); padding:.32em .65em .38em; clip-path:var(--dk-chip2); }
.pick:hover::after, .pick:focus-visible::after{ opacity:1; translate:0 0; }
```

Markup: `<button class="pick" data-cue="Change stance" aria-label="Change stance: Lead"
aria-haspopup="dialog"><span class="chip"><span class="pp">Lead</span><i class="pin"></i><i class="chev"></i></span></button>`.

## Watch-job action and its worker ("adorned action: spends a watch job")

```css
.watch-act{ --tok:max(calc(var(--bu) * 3.4), 30px); --cam:calc(var(--tok) * 1.45);
  padding:0 0 0 calc(var(--tok) * .5); filter:drop-shadow(var(--sh)); rotate:var(--rot, -1deg); }
.wa-frame{ display:block; clip-path:var(--dk-wa); background:var(--umber) var(--grain); padding:max(calc(var(--bu) * .3), 3px); }
.wa-in{ position:relative; display:block; clip-path:var(--dk-wa2); background-color:var(--ochre);
  background-image:var(--fibre), var(--grain); padding:.5em 1.15em .55em calc(var(--tok) * .62); }
.wa-in::before{ content:''; position:absolute; inset:.3em .32em; border:1.5px dashed rgba(58,40,30,.55); }
/* terra lozenges in the four corners: .wa-dm.t / .wa-dm.b ::before/::after, .4em squares rotated 45deg */
.wa-tok{ position:absolute; left:0; top:50%; height:calc(var(--tok) * 1.5); translate:-12% -52%; }   /* the lantern */
.watch-act[aria-disabled="true"] > .wa-frame, .watch-act[aria-disabled="true"] > .wa-tok{ opacity:.55; }
.watch-act[aria-disabled="true"] .wa-tok{ filter:url(#cut) grayscale(.8) drop-shadow(var(--sh)); }

/* the worker: bust in an arched frame, pinned, named */
.wks{ position:absolute; right:calc(var(--cam) * -.12); top:50%; translate:0 -60%; display:flex; flex-direction:row-reverse; }
.wk{ width:var(--cam); height:calc(var(--cam) * 1.22); rotate:var(--wr, 3deg); filter:drop-shadow(var(--sh)); }
.wk-cam{ position:absolute; inset:0; clip-path:var(--dk-niche); background:var(--umber) var(--grain); }
.wk-cam > span{ position:absolute; inset:max(calc(var(--bu) * .22), 2px) max(calc(var(--bu) * .22), 2px) 0;
  clip-path:var(--dk-niche); overflow:hidden; background-color:var(--sky); background-image:var(--fibre), var(--grain); }
.wk-cam img{ position:absolute; left:50%; top:4%; height:250%; translate:-46% 0; filter:url(#cut); }   /* head and shoulders */
.wk .pin{ left:50%; top:-.1em; translate:-50% 0; }
.wk-tag > span{ clip-path:var(--dk-chip); background-color:var(--pale); padding:.18em .55em .24em;
  font:400 13px/1 'IM Fell English SC', Georgia, serif; letter-spacing:.04em; }
```

## Set out ("the grandest action: Set out")

Three nested spans clipped to `--dk-niche`: umber (padding .34bu), ochre (.22bu), terracotta with
sand SC text `clamp(17px, 2.25bu, 32px)`, padding `1.55bu 3.1bu .85bu`. An ochre star
(`--dk-star`) at the head, two tassels (umber cord, ochre-to-terracotta fringe) hanging from the
base corners. `rotate:-1.5deg; filter:drop-shadow(var(--sh-lift))`; hover lifts 3px.

## Consequence card ("the step's consequence")

```css
.conseq{ filter:drop-shadow(var(--sh-lift)); rotate:-1deg; }
.conseq > .pp{ clip-path:var(--dk-pa); background-image:var(--fibre), var(--grain); }
.conseq.good > .pp{ background-color:var(--pale); }
.conseq.good > .pp::before{ content:''; position:absolute; inset:calc(var(--bh) * .9) calc(var(--bu) * .7);
  border:1.5px solid rgba(111,107,60,.55); border-radius:calc(var(--bu) * 1.2); }   /* plus the olive SVG sprig */
.conseq.bad > .pp{ clip-path:var(--dk-torn); background-color:var(--umber); color:var(--sky); }
.conseq.grave > .pp{ clip-path:var(--dk-torn); background-color:var(--soot); color:var(--sky); }
.conseq.grave::after{ /* wax seal */ border-radius:50%; background:radial-gradient(circle at 40% 38%, #C8503A 0 30%, #8E2A1C 70%); }
```

## Lanterns ("the lanterns: one per watch slot")

```css
.lanterns{ --th:max(calc(var(--bh) * 9.5), 38px); display:flex; align-items:center; gap:calc(var(--bu) * .9); }
.lant.lit::before{ content:''; position:absolute; left:50%; top:58%; width:calc(var(--th) * 1.15); aspect-ratio:1;
  translate:-50% -50%; border-radius:50%;
  background:radial-gradient(circle, rgba(244,214,150,.85) 0, rgba(226,181,122,.45) 38%, rgba(226,181,122,0) 70%); }
.lant.spent .cut{ filter:url(#cut) grayscale(.85) brightness(.72) drop-shadow(var(--sh)); opacity:.62; }
```

Order: lit lanterns for free slots first, then spent ones, then `<n> left tonight`. The row has
`role="img"` and `aria-label="1 of 2 watch jobs left tonight"`.

## Page turn ("page turn" CSS, "Router and page turn" JS)

```css
.leaf{ position:absolute; z-index:40; top:0; height:100%; width:50%; transform-style:preserve-3d; --lw:calc(var(--bu) * 50); }
.leaf.fwd{ left:50%; } .leaf.back{ left:0; }
.strip{ position:absolute; top:0; height:100%; transform-style:preserve-3d; will-change:transform; }
.leaf.fwd .strip{ transform-origin:0 50%; } .leaf.back .strip{ transform-origin:100% 50%; }
.face{ position:absolute; top:0; bottom:0; left:-1px; right:-1px; overflow:hidden; backface-visibility:hidden; }
.face.rev{ transform:rotateY(180deg); }
.dark{ background:linear-gradient(270deg, #1E1208, rgba(30,18,8,.62)); }          /* darker toward the outer edge */
.lite{ background:linear-gradient(90deg, rgba(255,244,214,.55), rgba(255,244,214,.9) 50%, rgba(255,244,214,.55)); }
.cast.r{ left:50%; transform-origin:0 50%; background:linear-gradient(90deg, rgba(30,18,8,.46), rgba(30,18,8,.38) 80%, rgba(30,18,8,0)); }
```

```js
const TURN = { ms: 900, strips: [.3, .25, .23, .22], bend: [0, .25, .33, .42], lead: 34, trail: 22, steps: 36 };
// per sample t in [0, 1]:
//   base = 90 * (1 - cos(PI * t))                         spine strip angle
//   b    = (t < .5 ? lead : trail) * sin(2 * PI * t)       bend; strip k rotates b * bend[k] relative to its parent
//   abs  = running sum of the strips' angles               each strip's angle to the page
const dark = p => .5 * (1 - Math.cos(rad(Math.min(p, 90))));    // shade opacity, front face uses abs, back uses 180 - abs
const lite = p => .26 * Math.exp(-Math.pow((p - 38) / 16, 2));  // sheen opacity
const done = (anim, ms) => Promise.race([anim.finished.catch(() => {}), new Promise(r => setTimeout(r, ms + 150))]);
// reduced motion: new pages fade in over the old, { opacity: 0 -> 1 }, 260 ms ease-out
```

Each strip's front face is a window on a clone of the old page (`inert`, `aria-hidden`) offset by
the strip's start; its back face a window on the next page. The two cast shadows scale on X to the
leaf's reach on each page (`sum of strip width * max(0, ±cos(angle))`) and fade in and out with it.
