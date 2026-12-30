---
plan-id: a-worlds-own-look
title: A world picks the look of its book by name, and the heist gets the caper poster
status: in-progress
created: 2026-12-30
author: claude-code (AI)
repo: OdinMB/worlds-into-games
themes: [handover]
decisions:
  - id: ADR-0066
    title: A look of the book ships with the client, a world picks it by name, and a build holds only that one
    status: proposed
    context: A world could change ten colours but not type, shapes, shadows or stage, and its author is promised to need no code.
    decision: "`look:` in book.yaml names one of the client's looks (paper, poster); the build takes in that look's folder alone, as `@look`."
  - id: ADR-0067
    title: Words take their colour from the paper they lie on, through inherited variables
    status: proposed
    context: The shared styles colour each word directly, for light paper only, so words on a dark page or card would vanish.
    decision: Shared styles name roles (--ink, --ink-soft, --ink-note, --ink-accent, --ring); a look sets them once per ground, and a test holds each pair to 4.5 to 1.
type: feature
complexity: complex
---

# A world's own look

## Problem

The heist plays in Salt Caravan's paper book with other colours: torn edges, old type, a toy theatre with
curtains. The owner chose another look for it, the caper poster, and a world has no way to ask for one. The
mock-up he saw covers one spread and works by overriding; the book has ten more.

**What the owner decided, 2026-12-30, in session:** "Adjust the book design to better fit the heist theme",
then, of three rendered looks, "first design": a jazz record sleeve bound as a book, midnight pages, beams of
light, big plain angular shapes, flat offset shadows. He was told that the pages behind long stories get
calmer than the mock-up, that pages, tabs and buttons stay where they are, and that Salt Caravan keeps its
look. Everything else here is the agent's.

**The target:** `DOCS/2026-12-30_heist-looks/jazz.png` (`now.png` beside it is today). This plan holds every
value needed from the stylesheet that drew it.

## Approach

A world writes `look: poster` in `book.yaml`. Without the line it has today's paper book, in its own colours
if it sets any. Both looks ship with the client, and a build takes in one.

The shared styles first get names for what a look changes, with today's values, so that Salt Caravan's
rendering does not change. The poster then gives those names other values, and restyles only what a name
can't reach.

### How a world names a look (ADR-0066)

- **Chosen: looks that ship with the client, picked by name.** An author writes one word. A look lives beside
  the class names it styles, so whoever changes a page sees both, and tests hold it.
- **Rejected: a stylesheet and fonts in the world's folder.** It would keep the heist's look out of shared
  code. But it ties a world to class names that nobody promises to keep, so a later change to the book breaks
  other people's worlds without an error, and authors are promised that they need no code.
- **Rejected: more settings in `book.yaml`** (fonts, shadow, edges). Beams, doorway and stage are shapes, not
  values, so settings can't draw the poster.

The poster is named for what it is and holds no word or picture of the heist; any world may pick it. Since a
build holds one look, nothing of the poster is in Salt Caravan's, fonts included.

**The poster brings its ten colours,** since a dark page can't stand on the paper book's palette. They live in
`content/book.py` and go into `client.json` under the world's own, so the page's head, the drawn icon, the
prompts and the tests read them where they read colours today. The heist's `book.yaml` drops its `colours`, so
they stand once. A world may still set any of the ten.

A look's facts stand in five places, each a lookup by the look's name, never an `if poster`: `book.py` (name
and colours), `prompts.py` (picture style), `head.ts` (the browser bar's colour), `plugin.ts` (which look mixes
its shades from the world's colours) and its folder. ADR-0066 and "Another setting" list them.

### Colour of words (ADR-0067)

Custom properties inherit, so a paper can say what ink is read on it. The shared styles use roles, and `:root`
gives them today's colours:

| Name | Today | For |
|---|---|---|
| `--ink` | `--soot` | words |
| `--ink-soft` | `--mid` | labels, running heads, status words, epithets |
| `--ink-note` | `--umber` | captions, hints, links, costs |
| `--ink-accent` | `--terra` | step label, drop cap, status, stance, *Lost* |
| `--ring` | `--terra` | the dashed focus ring |

The poster sets them once per ground, and **paints each paper from the same block**
(`background-color:var(--ground)`), so what the test reads is what the page shows. The table is under
"The poster's values".

- **Rejected: overriding each label's colour under `.page > …`.** `.lab` and `.who` stand on page, card and
  placard, so that is a long list, and a new page would be unreadable until someone notices.

### Fit

Titles, labels, names and buttons are Staatliches, text is Spectral, regular and italic
(`@fontsource/staatliches`, `@fontsource/spectral`, 6.0.1, both OFL-1.1, pinned exactly like the others).

**Both are set no wider than the IM Fell face they replace**, by `size-adjust` in the poster's own `@font-face`
rules. `said.ts` and `busy.ts` count characters to a line, measured with IM Fell, and hold only then; `pack.ts`
measures the real page and follows by itself. The mock-up used 90% for Spectral and 98% for Staatliches, and
broke the opening at the same words; no width has been measured yet, so milestone 2 does it.

- **Rejected: thresholds per look in `said.ts` and `busy.ts`.** Every look would have to be measured again.

**The poster sets only paint** (colour, shape, shadow, beams) **outside a container query.** It loads last, so a
size or padding of equal weight would also beat the compact book's rules, which carry measured fits. The
one exception is the title's size, with its line height lowered so that its box is no taller than today's.

### Calm pages

Full beams, as in the mock-up, only on the Challenge, the one spread where every word lies on paper of its
own. Every other page is plain midnight with one broad beam a tone lighter, and the same words are readable on
both tones. Readings and pickers are plain pale paper.

The beams are drawn by the page (`.page::before`), not by the bed beneath it. So they belong to a spread and
turn with the leaf, and no component changes.

### What stays as it is

Layout, markup, tabs, wording, the pictures' `#cut` filter, sizes other than the title's, the page turn's
motion and timing, and the drawn stand-ins (they take on the palette). The arch stays a wanted picture: the
road still shows it.

## The poster's values

**Palette.** Two colours are a shade darker than in the mock-up, because words failed on them:

| | Mock-up | Now | Why |
|---|---|---|---|
| terracotta | `#c23a26` | `#bf3825` | under sand words 4.47, now 4.61 |
| far (cards, desk) | `#3f7f86` | `#3a777e` | under pale words about 4.3, now 4.8 |

The others: umber `#161f3d`, mid `#4b5270`, sand `#f4ead2`, ochre `#f2b63c`, kraft `#202c54` (the page), soot
`#141a30`, sage `#24605f`, pale `#fff8e6`.

**Shades,** each from the ten, so a world's own colour carries through: desk and card `--far`; `--paper-light`
`--pale`; `--paper-empty` `--sky`; first leaf `--terra`, second `--ochre`. `--fibre:none`; `--grain` stays.
The one colour outside the ten is the shadow's ink, `#0e1530`.

**Grounds.** `color:var(--ink)` stands in every block, since `color` inherits as a computed value. Order in the
file as here: page and card, light, ochre, far, terracotta, dark, so a state comes after the paper it changes.

| Ground | On | ink | soft | note | accent | ring |
|---|---|---|---|---|---|---|
| kraft, and `--beam` (kraft with 10% far) | `.page` | pale | sand | sand | ochre | pale |
| far | `body`, `.card` (painted by its `::before`) | pale | pale | pale | pale | pale |
| sand | `.placard > .pp`, `.chip > .pp`, `.signon .tag > span`, `.campfig .tag > span`, `.wait-cap > span`, `.rd-place > span`, `.conseq.quiet > .pp` | soot | mid | umber | terracotta | terracotta |
| pale | `.picker > .pp`, `.ch-known > .pp`, `.hd-whole > .pp`, `.card .who .chip > .pp`, `.read-pick .chip > .pp`, `.idesc .chip > .pp`, `.mark-wound .chip > .pp`, `.conseq.good > .pp`, `.wa-taken > span` | soot | mid | umber | terracotta | terracotta |
| ochre | `.tab`, `.plain > span`, `.wa-in`, `.lit-rib > span`, `.card .stance.unset .chip > .pp`, `.rd-here > span`, `.signon[aria-pressed="true"] .tag > span`, `.snd-switch[aria-checked="true"] .snd-on > span` | soot | soot | umber | soot | soot |
| far | `.snd-on > span` (*Off*) | pale | pale | pale | pale | pale |
| terracotta | `.ttl > .pp`, `.tab.on`, `.so-cap > span`, `.campfig[aria-current="true"] .tag > span` | pale | pale | pale | pale | pale |
| umber | `.tab[data-tab="history"]` (before `.tab.on`), `.pick::after`, `.tip`, `.slip > .pp`, `.wound-slip > .pp`, `.conseq.bad > .pp`; in the compact query `.rd-end .hint` | sand | sand | sand | ochre | sand |
| soot | `.conseq.grave > .pp` | sand | sand | sand | ochre | sand |

- A selector here needs at least the weight of the shared rule that paints the same paper. A tab is painted by
  its `::before`, the History tab's by `.tab[data-tab="history"]::before`. *Off* comes before *On*.
- A focused tab's ring lies on the desk, not on the tab: `.tab:focus-visible` keeps `--ring:var(--pale)`.
- Never for words: anything light on ochre; sand on far (4.3); mid or terracotta on ochre (4.2 and 3.0).

**Shadows,** no blur, so an offset silhouette in the shadow's ink:

| | Offset |
|---|---|
| `--sh` | .22bu, .3bu |
| `--sh-lift` | .4bu, .6bu |
| `--sh` on `.placard` | .55bu, .6bu |
| picker | 5px, 6px |
| tab, sound tag, upright note's paper | 2px, 3px |

Cut-out pictures (`.cut`, `.ipic`, `.so-pic`) keep today's soft one, in that ink.

**Outlines** (`outlines.ts`), by the names in `deckle.ts`; the others stay:

| Name | Shape |
|---|---|
| `page-l`, `page-r` | `polygon(0 0,100% 0,100% 100%,0 100%)` |
| `pa` | `polygon(0 3%,99% 0,100% 96%,1.2% 100%)` |
| `pb` | `polygon(0 0,100% 5%,98.6% 100%,.8% 95%)` |
| `pc` | `polygon(1% 0,100% 2.5%,98.8% 100%,0 97%)` |
| `chip`, `wa` | `polygon(0 6%,98% 0,100% 94%,2% 100%)` |
| `chip2` | `polygon(2% 0,100% 8%,98% 100%,0 92%)` |
| `card` | `polygon(0 1.5%,98% 0,100% 98.5%,3% 100%)` |
| `pk` | `polygon(0 1%,99% 0,100% 99%,1% 100%)` |
| `tab` | `polygon(7% 0,100% 7%,96% 100%,0 100%)` |
| `cart` | `polygon(0 12%,97% 0,100% 86%,2.5% 100%)` |
| `ribbon`, `ticket` | `polygon(0 10%,97% 0,100% 90%,3% 100%)` |
| `wa2`, `torn`, `lantern-back` | `polygon(0 4%,99% 0,100% 95%,1% 100%)` |
| `gift-a`, `gift-b`, `gift-c` | `polygon(6% 0,100% 8%,92% 100%,0 90%)`, `polygon(0 8%,92% 0,100% 94%,8% 100%)`, `polygon(10% 4%,96% 0,100% 90%,0 100%)` |
| `floor` | `polygon(0 20%,100% 0,100% 100%,0 100%)` |
| `pool` | `polygon(12% 0,88% 0,100% 100%,0 100%)`; the camp's moon shares it, so `.moon` gets `--clip:circle(50%)` |

**Beams,** a variable `--beams` on the page, painted by `.page::before` (`position:absolute; inset:0;
z-index:2; pointer-events:none`, over the bed's paper and under the fold's shade at 3), with the grain:

- Challenge, left: `linear-gradient(108deg, transparent 0 24%, <ochre at 92%> 24.1% 50%, transparent 50.1%)`
  over `linear-gradient(180deg, transparent 0 74%, var(--terra) 74.1%)`.
- Challenge, right: `linear-gradient(76deg, var(--terra) 0 13%, transparent 13.1%)` over
  `linear-gradient(104deg, transparent 0 82%, <far at 60%> 82.1%)`.
- Every other page: one beam in `--beam`, `108deg` from 24 to 50% on the left, `72deg` from 24 to 50% on the
  right.
- Desk: a 14% wide band at 115deg, umber at 35%.

## Changes

Milestones in order; each ends with all checks green (`CLAUDE.md`, "Run and test", plus typecheck and
`npm run client:build`) and one commit. Nothing is pushed.

**Others work in this folder.** Commit with a pathspec, never `git add -A`. `worlds/long_weekend/book.yaml` is
also being edited (its `picture_style`): look at its diff before editing, touch only the lines named below,
and say so in the commit message if another's change goes along.

### Milestone 1: names for what a look changes, and nothing looks different

| File | Change |
|---|---|
| `client/src/book/book.css` | At the top, one commented group, "what a look may change": the five names above, `--face-text:'IM Fell English'`, `--face-title:'IM Fell English SC'`. The rules use them |
| `client/src/book/{articles,uprightNote}.css`, `challenge/challenge.css`, `crew/crew.css`, `end/end.css`, `episode/episode.css`, `history/history.css`, `rest/rest.css`, `settings/settings.css`, `start/crewPick.css`, and `world/standIns.tsx` (its inline `font`) | The same names in place of the literals |

- Only the family's name becomes a variable; the fallbacks stay written out, since `body` has one more than
  the rest: `font:… var(--face-title), Georgia, serif`.
- `color:var(--mid|--umber|--soot|--terra)` becomes the ink of that name, and `outline:2px dashed var(--terra)`
  becomes `var(--ring)`. Backgrounds, strokes and light words on dark paper (`--sky`, `--pale`, `--ochre`) stay.

**Proof that nothing changed.** Build before and after. A throwaway script in the scratchpad writes each new
name's value back into the new stylesheet and compares: only the declarations of the names may differ. This is
the proof for the styles; the page comparison below knows elements and words only.

### Milestone 2: `look`, and the poster's type, grounds and shapes

**First, the widths.** A throwaway test (deleted after) reads the advance widths from the font files (`woff2` is
Brotli, which Node's `zlib` opens) and adds them up over the stories, descriptions and names of both worlds:
Spectral against IM Fell English, regular and italic each, and Staatliches against IM Fell English SC, letter
spacing included. `size-adjust` is the largest whole per cent, at most the mock-up's, at which the face is no
wider on the whole and no more than 2% wider on any text over 80 characters. The numbers go into a comment
in `type.css`. If the files can't be read that way, take 88% for both Spectral cuts and say so in the report.

| File | Change |
|---|---|
| `server/src/worlds_into_games/content/book.py` | `LookName = Literal["paper", "poster"]`; `Book.look: LookName = "paper"`; `LOOK_COLOURS` (empty for paper, whose colours are `index.css`'s); a property `Book.palette`, the look's colours with the world's over them. A wrong name is already told well (`reading.py`, `literal_error`) |
| `server/src/worlds_into_games/world_kit/client_file.py` | `colours` is `book.palette` |
| `server/src/worlds_into_games/world_kit/prompts.py` | The style for a world without `picture_style`, one per look: `_paper_style` as today, and for the poster flat angular shapes in few flat colours, one light source, no outlines, no torn edges. Colours from `book.palette` |
| `client/src/looks/paper/index.ts` (new) | *Responsibility:* the paper book's fonts, moved from `main.tsx`. *Exports:* `outlines`, empty |
| `client/src/looks/poster/index.ts` (new) | *Responsibility:* brings in the poster's styles, in the order below. *Exports:* `outlines` |
| `client/src/looks/poster/outlines.ts` (new) | *Responsibility:* the shapes above. *Exports:* `outlines` |
| `client/src/looks/poster/type.css` (new) | *Responsibility:* the faces. `@font-face` for the latin and latin-ext files (`url('@fontsource/…/files/…woff2')`, `font-display:swap`), each with the `unicode-range` of the package's own CSS, else both files claim every letter |
| `client/src/looks/poster/grounds.css` (new) | *Responsibility:* the names' values, the shades, and the block for each ground; the only file the contrast test reads |
| `client/src/looks/poster/spreads.css` (new) | *Responsibility:* shapes, shadows and beams, in sections by spread |
| `client/src/book/deckle.ts` | `installDeckles(root, outlines)` writes a look's shapes over the torn ones, so nothing needs `!important` |
| `client/src/main.tsx` | `import { outlines } from '@look'` as the **last** import, so that a look's rules follow every spread's |
| `client/world/plugin.ts` | Alias `@look` to `src/looks/<look>/index.ts`, where `<look>` is `book.look` in `client.json`, or `paper` where an older file has none; an unknown one is an error naming those there are. `data-own-colours` only for the paper look. In dev, restarts Vite when a rewritten `client.json` names another look |
| `client/world/head.ts` | `HeadBook.look`; the browser bar's colour is the desk's: `sand` for paper as today, `far` for the poster |
| `client/src/world/world.ts`, `client/tsconfig.app.json` | `Book.look: string`; the path `@look` to the paper look |
| `client/package.json`, `client/package-lock.json` | The two font packages (`npm --prefix client install --save-exact …@6.0.1`) |
| `worlds/long_weekend/book.yaml` | `look: poster`; `colours` and its comment go. Then `npm run world -- build` for both worlds |
| `README.md`, `world_kit/template/book.yaml` | Step 5 says that the style is the same in every world: now the two looks and what each is like. The table's `book.yaml` row. The template gets `#look: poster` with two lines on it |
| `.context/development.md` | "What the client reads of a world" (which colours mix the shades, what is the same in every world), Fonts (where the game's are imported), and in "Another setting" a paragraph on looks and how to add one |
| `.context/decisions/`, `.context/decisions.md` | ADR-0066 and ADR-0067, promoted. 0066 says why a look's rules for all spreads stand together, unlike ADR-0035: they change with the look, and a build must be able to leave them out |

In `spreads.css` now, what every spread shares: curtains and the title's backing hidden, straight covers and
page edges, flat terracotta pins and slider thumb, the shadows, the title (terracotta slab, -3deg on the
Challenge, elsewhere its turn of today; its size as large as the measured widths allow without a longer line
than today, at most the mock-up's `clamp(22px, 4bu, 58px)`), and icon strokes (`stroke` attributes in
`paper.tsx` and `Tabs.tsx`, which a style rule beats). The sprig's leaves have an inline fill, so that one rule
needs `!important`.

### Milestone 3: the Challenge and the crew pick, as in the mock-up

- **Beams** as above, the calm one on every other page.
- **Stage:** sky, dunes, floor, lip and arch hidden; the plate takes the whole stage
  (`width:min(100cqw, 150cqh)`, standing on its foot), so it still gives way first when the page is short.
- **Cards:** a beam behind a filled card's figure (`polygon(40% 0,60% 0,100% 100%,0 100%)`), none on a bust in a
  tag, list or mark. The empty slot is a dark doorway with a beam and a plain silhouette, from the three `i` of
  `.hole`: umber `polygon(8% 6%,96% 0,100% 100%,0 96%)`; ochre `polygon(38% 0,62% 0,100% 100%,0 100%)`; the
  figure umber, 46% high, 26% in from each side, `polygon(50% 0,64% 4%,69% 18%,62% 30%,88% 42%,100% 100%,0
  100%,12% 42%,38% 30%,31% 18%,36% 4%)`.
- **Crew pick:** the picked stand in a beam on an ochre tag.
- **States:** hover lifts with the longer shadow; Set out waiting stays faded, its reason unfaded.

### Milestone 4: every other spread

- **Steps, wait, told page:** calm pages. The plate without scenery, the sent members at its foot. Step
  ribbons past in `far`, now in ochre, ahead in sand. Consequences: pale with a plain sage bar and the sprig in
  sage; umber; soot with a flat terracotta seal.
- **Crew and Resting place:** a beam in place of glow and pool behind the chosen member, a plain `far` strip as
  the lineup's floor, lit lanterns with a flat light, action frames in umber and ochre.
- **History:** the road's edge in soot, behind in `far`, ahead in ochre; a passed well ringed in sand.
- **Words that a fade makes hard to read:** in the who-picker a member on another card fades in the picture
  only; a gain already had (`.ra-g.had`) at .75.
- **Page turn:** `.dark` and `.cast` from `rgba(8,11,26,…)` at today's strengths; `.lite` in
  `rgba(200,215,255,…)` at half of today's, since a cream sheen looks like fog on a dark page.
- **Reduced motion:** the pages fade in over the old ones in `.xfade`, which has no paper or fold of its own. So
  there `.page::before` also paints the page's paper under the beams and its half of the fold's shade
  (`--fold-l`, `--fold-r`, 8% wide at the spine) over them; else the shade vanishes and pops back.
- `.claude/skills/worlds-into-games-style/SKILL.md`: a short section "The poster look", what belongs to every
  look and what to paper, and the new files in its table.
- `concept/decisions.md`, one entry, "The heist's own look": the owner's words and choice as above, 2026-12-30,
  firm; then the agent's choices awaiting his word: any world may pick the poster; full beams on the Challenge
  only; the two darker colours.

### Milestone 5: what the browser shows

The coordinator's list, worked off. Each fix of a fit names the size that needed it in a comment and stands in
`spreads.css`, unless it is a fault of the shared styles, which must not move Salt Caravan.

## Verification

**By the implementer, each milestone:** the checks, and for Salt Caravan the stylesheet comparison of
milestone 1 against the build before it (from milestone 2 on, only the fonts' place in the file may differ).
Also the page comparison, `bash
C:/Users/User/AppData/Local/Temp/claude/s/586481234637/scratchpad/baseline/make/capture.sh <name>` from the
repository root. Its own reference is an older commit, so run it once **before milestone 1** and compare each
later run's folder with that one; the stand-ins' inline font is the one expected difference. If the scratchpad
has been cleared, the stylesheet comparison and the tests stand alone; say so.

**By the coordinator, in the browser,** after milestones 1, 3 and 4. The implementer has no browser: it goes on
without waiting, and lists in its report what has not been looked at.

- Salt Caravan: screenshots before and after, 1440x900 and 844x390, equal pixel for pixel, a page turn and
  the crew pick among them.
- The heist: every spread at 1440x900, 1280x720, 844x390, 750x340 and 667x325, and the note at 390x844; a page
  turn both ways, reduced motion, keyboard focus on each kind of control, a change of `look` while
  `npm run dev` runs.
- On each, a throwaway script lists type under 13px, words outside their page or cut by a parent (but for the
  deliberate `line-clamp` and ellipsis), and words under 4.5 to 1 against the paper they lie on.
- Fits at their limits: three speakers of about 130 characters on the told page, a busy History entry, a
  step of five beats, a 560-character epilogue, a refusal slip, five picked with two-line items, six rest
  actions, sixteen items at 1366x768, the longest title.
- Once: the heist without its pictures, for the stand-ins on midnight, and a world with `look: poster` and
  one colour of its own.

## Tests

- `server/tests/test_content_book.py`: no look is paper with no colours; the poster's palette has all ten, and
  a world's colour wins over it; an unknown look is refused at `look`, naming the two there are.
- `server/tests/test_client_files.py`: the names in `LookName` are the folders of `client/src/looks/`.
- `server/tests/test_world_kit.py`: the prompt of a poster world without a style asks for no torn paper.
- `client/src/looks/contrast.test.ts` (new; there is none today): every block of `grounds.css` that names a
  `--ground` sets all five names and has each ink at 4.5 to 1 or more on it, `--ring` at 3 to 1; the page's
  inks also on `--beam`. It resolves `var()` and `color-mix(in srgb, …)` from the file and the palette in the
  heist's `client.json`. The paper look is left out: its labels on the page have 3.6, and it must stay as it is.
- `client/src/book/deckle.test.ts`: a look's outline replaces the torn one, the others stay, and every name in
  the poster's `outlines.ts` is one `deckles()` has.
- `client/world/plugin.test.ts`, `head.test.ts`: the alias follows the look, a file without one gets paper, an
  unknown one is an error, the poster is not marked `data-own-colours`, a changed look restarts the dev server
  and any other change does not, the bar's colour.
- `client/world/build.test.ts`: Salt Caravan's game holds nothing of the poster (a rule of it, its fonts), the
  heist nothing of IM Fell's files; the poster's rules stand after the last spread's; the heist's page is no
  longer marked `data-own-colours`; no font or style comes from another host.

No tests for the palette's values, shapes or wording.

## Out of Scope

- Pictures and sounds, the overview, deploying, Salt Caravan's look, its low contrast included.
- A third look, looks made by a world's author, a check of a world's own colours for contrast in
  `npm run world -- check`, stand-ins drawn in the poster's manner.
- Splitting `book.css`. It is large (782 lines, ported whole, ADR-0024); this plan adds a few names to it and
  keeps every look's rules out of it.
