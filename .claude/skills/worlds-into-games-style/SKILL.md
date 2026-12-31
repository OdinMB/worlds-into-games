---
name: worlds-into-games-style
description: >
  Visual identity and voice for "Salt Caravan" (worlds-into-games), the Paper Proscenium
  storybook look of the game. Consult this skill BEFORE creating or changing any visual
  or written asset for this game: UI screens, components and page layouts in client/, the book
  and its page turn, cut-paper illustrations and cut-outs (crew, items, challenge plates, scene
  vignettes, ornaments), image-generation prompts, marketing or social images, and any
  player-facing copy in the book's voice.
user-invocable: true
---

# Salt Caravan: Paper Proscenium

## The direction

The game is a storybook held open on a desk. Every spread is a toy-theatre stage made of
layered, tinted handmade paper: umber nearest, mid-brown and far tan behind, a sand sky, one
terracotta accent. Pictures are cut-outs that stand free on the stage and never sit in
rectangles; words are printed in IM Fell on torn paper placards pasted slightly askew; anything
the player can change is a pinned paper chip that plainly invites a click. Nothing moves except
the page itself, which turns like real paper. The mood is theatrical restraint about a working
salt caravan in a desert of wells: labour, debt, courtesy to the unseen, never Arabian Nights
pastiche (the music alone may play with it: "Sound" below). Owner's decisions behind this: `concept/decisions.md`, entries "Book look: Paper
Proscenium", "Page turning is animated", "Presentation", "Book structure" and "One item per crew
member" (the earlier "Look" entry's black silhouettes are replaced by tinted layered paper).

**Canonical reference:** `prototypes/wings.html` is the approved design, the owner's pick of four
crew-switcher variants. Its CSS and markup are the source of truth for layout, components and
motion; long excerpts are in `references/book-css.md`. Open it with any static server from the
skill folder; its routes are `#challenge`, `#turn`, `#camp`, `#crew-<id>` and `#history`. It stays
the record of the approved original: the game's book has since lost the Camp spread and gained
Crew, Items, Rites & Customs and, while the crew stand at one, the Resting place ("The book"
below; the game's routes, `#rest` among them, are in `.context/development.md`).

**The book and the world in it:** the layout and the components belong to the book, in every world. The desert
is Salt Caravan's alone: its sentences (many quoted below), its pictures and its sounds are in
`worlds/salt_caravan/`. No world's words stand in the book's code: a sentence that names the desert goes into
`book.yaml`, with a neutral default in the server's `content/book.py`. *Rite* and *custom*, below, are Salt
Caravan's names for the two: each world gives its own in `setting.yaml` (the heist: *warm-up*, *house rule*), and
the client reads them from `kinds` in `client/src/world/world.ts` (ADR-0068).

**The book has two looks,** and a world names one in its `book.yaml`. This kit describes `paper`, Salt Caravan's
and the default; the other is under "The poster look". A world can also replace any of the ten colours.

**Not covered:** the overview before the game and the legal pages. They have a look of their own, in
plain modern type and colour, in `client/src/site/` (ADR-0056).

## Palette

| Token (prototype / client) | Hex | Role |
|---|---|---|
| `--umber` / `umber` | `#3A281E` | Nearest paper layer, cover, frames, title backing, bad consequence |
| `--mid` / `mid` | `#7C5A3C` | Middle layer, curtain swag, labels, running heads, secondary text |
| `--far` / `far` | `#B08A5E` | Far layer and dunes, the road behind, the History tab |
| `--sky` / `sand` | `#EFDDBC` | Sky, placards, chips, text on dark paper |
| `--ochre` / `ochre` | `#E2B57A` | Horizon, tabs, a resting place's action frames, "You camp here", the road ahead |
| `--terra` / `terracotta` | `#B4532A` | The only accent: active tab, curtains, Set out, chevrons, drop caps, focus rings, "Lost" |
| `--kraft` / `kraft` | `#DCC39A` | The page itself |
| `--soot` / `soot` | `#2C1F16` | Body text, grave consequence; the darkest colour anywhere |
| `--sage` / `sage` | `#6F6B3C` | "Gained", the good consequence's rule and sprig |
| `--pale` / `pale` | `#F4E8CC` | Good consequence paper, name chips, crew-card chips |

Supporting paper tints: desk `#E4CFA9`, page beds `#B7976A` and `#CBAE80`, crew card `#E0C495`,
second placard `#E9D3AC`, empty chip `#CFB386`, empty niche `#C9AB7C` with its edge `#A88758`. In the
client they are variables at the top of `book.css` (`--desk`, `--paper-card`, ...), mixed from the ten in
a world that sets its own colours, so name the variable, never the hex. The client's Tailwind `@theme`
(`client/src/index.css`) holds all ten colours, `sage` and `pale` included; the client's
stylesheet defines the prototype's names from them (`--umber: var(--color-umber)`), so the
palette lives in one place.

Rules: never pure black (shadows use warm `rgba(30,18,8,…)` or `rgba(44,31,22,…)`); terracotta
marks one thing per area, not decoration; paper is flat tint plus texture, never a gradient.

## Typography

Three free IM Fell faces (SIL Open Font License, the licence shipped in each package), served
from the game's own origin: the pinned `@fontsource/im-fell-dw-pica` (regular and italic),
`@fontsource/im-fell-english-sc` (regular) and `@fontsource/im-fell-english` (regular and
italic) packages, imported in `client/src/looks/paper/index.ts` (latin subset, `font-display: swap`); no
request goes to Google. The family names are the Google ones, so the look is unchanged. Fallback
`'Iowan Old Style', Georgia, serif`. Client tokens: `font-fell`, `font-fell-sc`, `font-pica`.

Sizes scale with the book: `bu` = 1% of the book's width (`1cqw`), clamped to a floor and a cap.

| Role | Face | Size |
|---|---|---|
| Spread title (challenge, The Crew, Items, Rites, Customs) | Fell English SC | `clamp(19px, 3bu, 44px)`, line 1.04 |
| Entry or trait name; a crew member's name in the Crew spread's right-page header | Fell English SC | `clamp(16px, 2.1bu, 31px)` |
| An entry written out on Items or Rites & Customs: name / words (the chosen rite's and custom's words in their slots: the same words' size) | SC / Fell English | `clamp(14px, 1.4bu, 20px)` / `clamp(13px, 1.1bu, 16px)` |
| Reading text, openings, consequences | Fell English | `clamp(14px, 1.75bu, 25px)`, line 1.28 |
| Short reading text, lists, beats | Fell English | `clamp(13.5px, 1.4bu, 20px)`, line 1.28 |
| *What the crew know* on its placard | Fell English | `clamp(15px, 1.4bu, 20px)`, line 1.25; smaller in steps, never below 13px, where the page is full (`client/src/book/useFit.ts`) |
| Labels and section heads (diamond bullet) | Fell English SC | `clamp(13px, 1.1bu, 17px)`, tracking .09em, `mid` |
| Running head (step and told pages only) | Fell English SC | same, tracking .14em, `mid`, centred |
| Chips (crew, stance, item, rite, custom) | Fell English / SC for names and stances | `clamp(13px, 1.35bu, 20px)` |
| A resting place's action: title / its cost line | SC / Fell English italic | `clamp(14px, 1.55bu, 22px)` / `clamp(13px, 1.1bu, 16px)` |
| Set out | Fell English SC | `clamp(17px, 2.25bu, 32px)`, tracking .1em |
| Tabs | Fell English SC | `clamp(13px, 1.3bu, 19px)`, tracking .07em |
| Cue tags, name tags, captions | Fell English (italic) or SC | 13px fixed |

Italic carries secondary voice: epithets, status words, costs, empty-slot prompts. The opening
paragraph of a challenge, and a resting place's description, gets a terracotta SC drop cap.

**Phone held sideways (test at 844x390, and at 750x340 and 667x325, what a browser's bars leave):**
nothing below 13px, short reading text 13.5px. The book's ratio widens from 1.6 to 2.1 when the
viewport is landscape and at most 540px tall (2 below 750px of width, 1.86 below 716px), its height
never falls under 344px, the page scrolling the rest and each turn opening at the top, and a compact
layout applies when the book is at most 860px wide
(`@container book (max-width: 860px)`): busts instead of full figures on crew cards and crew pick
slots, each with one gifts mark in place of its row of gift badges, the Challenge's stage giving
way first, the city's road hint on hover or focus and the camp's place left to the Rest spread. **Desktop full, phone taps:** a crew member's marks and item, every entry of Items and
Rites & Customs, the Challenge's *What the crew know*, and the Resting place's *Heard of the road
ahead* and what each action does are drawn twice, whole (on paper slips and placards) and as a
*Read* chip, and the book's container query shows the whole form there only on a book wider than
1100px (`whole-only` and `compact-only`; ADR-0026), where the 13px floor still lets it fit its
page. The Challenge's chosen rite's and custom's words are written in their slots, cut to a few
lines, on a book wider than 860px; a compact book shows the slots' cut-out and name only, the
words a tap away in the picker's line. The Resting place prints no limit
line: its lanterns and its foot chip's *up to three* keep the visit's limit.

**Phone held upright:** there is no upright layout (`concept/decisions.md`). A placard on a bare desk
covers the screen and asks to turn the phone: *This book is wider than it is tall. Turn your phone
sideways, and it opens whole.*, and smaller, *If nothing turns, your phone’s rotation is locked.* It
shows on touch screens held upright up to 612px wide, on every spread, and only turning the screen
puts it away. A change to the tabs' number or words moves that width: measure it again
(`client/src/book/UprightNote.tsx`).

## The book

- **Two-page spread, always.** The book keeps its aspect ratio and fits the viewport:
  `width: min(100vw - 40px, (100svh - top - 26px) * ratio, 1320px)`. Umber cover with grain,
  two offset page beds under each page (stacked page edges), kraft pages with fibre and grain,
  each page's outer edge deckled, a soft gutter shadow at the fold.
- **Curtain swags** (mid and terracotta) hang at the outer top corner of every page: the
  proscenium.
- **Tabs on top**, tucked behind the pages at the top right: History (far), Rest (only while the
  crew stand at a resting place whose visit is open), Challenge, Crew, Items, Rites & Customs
  (ochre), and last Settings, drawn as a small cut-paper gear (sand, umber outline, terracotta
  hub; *Settings* is its accessible name). Where the book has no Settings tab, on the crew pick
  (which has no tabs at all) and at the run's end, the same gear stands in that place as a button
  (`client/src/settings/GearButton.tsx`) and opens the sound's controls and the site links on itself,
  since the game sounds there too. The active tab is terracotta with sand text, raised and
  turned −1°. The Crew spread belongs to Crew; after Set out, Challenge opens the encounter step.
  Once the run has ended the road is over: History and *The End*, whose *Set out again* begins
  anew.
- **Spreads:** Challenge, where the book opens unless a visit is open (left: the challenge on its stage, its opening,
  then *What the crew know* (what is at stake, its signs, the hour and weather it is crossed in,
  the rumours heard on the road, then the parts recon turned face-up by their labels and the
  clues, each *Heard at* the resting place it came from), written out on its placard on a book
  wider than 1100px and a *Read* chip below that; right: three equal crew cards with one stance
  and one item each, an empty card as tall as a filled one so that choosing someone moves neither
  the figures nor the page (every who chip makes room for both a name and trade and the longer
  question, and an empty card's hidden chips keep the stance's and the item's room; an old trade
  keeps one line and an item's name two, cut short, the tip and the pickers giving them whole;
  `client/src/challenge/LoadoutCard.tsx`), over a member's figure the icon of a wound (top
  left) and along its bottom the pictures of their gifts (see Gift badge; on a compact book one
  gifts mark at its bottom right, see Gifts mark), then the rite and the custom as two slots side
  by side under the cards, each half the page's width on the crew cards' paper and turn, opening
  with its small label *Rite* or *Custom* (one each, of those the crew know;
  `client/src/challenge/PrepCard.tsx`): a chosen piece's cut-out beside its name in SC on the
  picker chip (the name cut at two lines), and on a book wider than 860px its words under them,
  cut to four lines (three on a book up to 1100px), the chip's tip (opening above the slot, its
  cue tag below, since the slots sit near the page's foot) and the picker's line under its title
  giving them whole (ADR-0043); an empty slot a small niche and *Add a rite* or *Add a custom* in
  mid italic, keeping the words' room; each part of a slot a fixed height in its own type, never
  from its words, so choosing moves nothing; Set out, which also ends a stay at a resting place;
  no label over the
  cards; the figures give way where the page is short), Resting place, beside
  the Challenge and where the book opens while the
  crew stand at one whose visit is open (left: the place's name on its cartouche over *a resting
  place*, its picture on the camp's stage under the moon, its description on a placard with the
  drop cap, then *Heard of the road ahead*: the next threshold once recon found something there
  and each later one recon reached,
  each with its plate, name and ordinal (*fifth threshold*), then its parts face-up and its clues,
  each *Heard at {place}*, written out
  on the second placard's paper above an 1100px book and a *Read* chip with a count line below,
  or *Nothing heard yet of the road ahead.*; right: the lanterns of the actions left, hung at
  staggered heights and slight tilts on an umber deckled backing, then the place's actions in two
  columns, each an adorned action with its cost and, above 1100px, *What each does* written under
  it (its words, then *Gains* with the items' pictures or *Teaches one of* with the rites' and
  customs' pictures, those known faded with *, known*); below 1100px a *What each does* chip at
  the foot's left reads them all; the foot's ticket *To the Challenge*), Encounter step (left:
  the step in words over its title, *The second step*, then the step's beats, picture beside
  placard, alternating sides, stacked from the top with a fixed gap; the beats appear one at a
  time, on a tap, a click, Space or Enter anywhere on the step's pages, each in the place packed
  for it from measured heights (`client/src/episode/pack.ts`, ADR-0042): the left column, then the
  right page's above the stage, then the step's next leaf, a further spread of the same step turned
  like any page, whose left page has *The second step, continued* (no cartouche) over its beats and
  *Earlier* at its foot, which turns back a leaf; a desktop's spread holds about five beats, a
  phone's two, so a five-beat step takes three leaves there; no beat moves once shown and nothing
  scrolls, unless a single beat is taller than its column; the telling's first beat, as the player
  leaves the wait, and a new page's first, appear with no further tap; right: the step counter, three ribbon bookmarks hung by the fold from
  just under the page's top, paper left between them and the tab row (a step passed short in tan,
  a step to come short in pale sand, the step being read long in a terracotta muted toward umber,
  never the active tab's bright terracotta; accessible name *The second step of three*;
  `StepRibbons` in `client/src/book/paper.tsx`, the owner's pick of 2026-11-29: the crew are not
  travelling during an encounter, so no road or tracks), then the right page's beats, stacked from
  the top just under the short ribbons (the long one passes behind a beat there), then the tableau
  on its stage, half the page's height, then, its own tap after the step's last beat and only on
  the step's last leaf, the consequence card, Gained/Lost, or for a step that ended with none the
  quiet slip, plain sand paper with no sprig or seal and an italic *Nothing was gained or lost.*,
  right under the stage, touching it, in room kept for it (a little more on a compact book); the
  beats, the stage and that room keep one place on every leaf, so a leaf with no beat on its right
  page has open paper above the stage (ADR-0044); at the foot, every state at the told foot's
  larger ticket size, *Go on* while more of the step has arrived, italic *The teller goes on…* on
  the disabled ticket while the next part has not (a tap then does nothing), and *Read on* once
  the consequence is shown, *Go on* and *Read on* with a small cut-paper tapping hand in terracotta
  at their left (`TapGlyph`); left untouched 6 s, either lifts about 3px and settles every 3 s
  until the reader goes on (the nudge; none under reduced motion); otherwise no animation, a beat
  simply appears; under the *All at once* reading setting every part appears as it is placed,
  leaves and steps still turning on a tap;
  `client/src/episode/BeatColumn.tsx`, the reader in `client/src/episode/useReader.ts`, ADR-0041),
  the encounter summary after the crossing (the told page, with no label or running head of its
  own; left: the challenge's name on its cartouche and as the running head, its
  plate on the stage, which gives way first and goes once squeezed to a sliver, then the epilogue
  on its placard with the drop cap, set smaller the longer it runs (from 200 characters its type
  eases down to the short reading size at 600; the arbiter has written 560); right: *The
  crossing* on a placard of its own at the top, every Gained and Lost of the steps with whom it
  fell on in brackets, what was given up and who stayed behind, marked as History marks them, a
  *Read* chip on a compact book; then *What the crew said*, every forward member's line written
  out on a placard beside the speaker's bust (the figure cropped as a compact loadout card crops
  it), the name in mid italic over the line (up to a 960px book the line runs on after the name,
  beside a bust two lines tall), and on any book where the lines run too long for a compact page
  a *What the crew said* chip instead, opening them, busts and all (`client/src/episode/said.ts`
  counts the lines: the crossing above them leaves a wider book no more room); then *The road
  goes on*, a ticket larger than a plain one; an untold threshold keeps the plate on the left and
  puts its one line at the top of the right page above *Set out again*; History's entry keeps the
  arbiter's told picture; nothing that was hidden at the threshold is turned face-up after it),
  Crew, one spread for the whole crew (left: *The Crew* on its cartouche over *at {place}* at
  a resting place or *camped on the road*, the place's picture (the wild camp's on the road) under
  the moon, and under it every member, those who stayed behind too (Crew state as shapes, below), standing in a line with their status and first
  wound, beside the figure the bandage of a wound, each a link to their details, the one shown
  lifted higher and a little larger on a terracotta tag, in a warm glow over the pool of light the
  others lack, the others' figures faded until hovered or focused; right: that member's
  name, old trade, status and the same icon, then on a wide book each part opening with its
  label on a short dashed rule: *Gifts*, each with its picture and Cost on a paper slip of its own
  (on a narrower book each gift's chip carries its picture); *Wounds and scars*, only when there
  are any, the Wound on a torn umber slip with sand words (the bad consequence card's paper) and a
  lone Scar on a plain sand slip (two or more scars stay their one *Scars* chip on any book, so
  the page holds them); *Carries*, one slip with the item's picture, the small exchange icon
  pinned over its top right corner, its name and description; and *Remembers*; choosing a member
  on the left redraws the right page without a turn, ADR-0027), Items (*What the Caravan Carries*:
  only what the caravan can use, the items walking members carry and the spares, each on a slip
  with its cut-out and its words, and pinned over the slip's top right corner who carries it as
  pictures, each carrier's small bust on a cut sand blob, overlapping when there are several, a
  bare-icon pick whose cue tag names the carrier and whose press opens their reading (ADR-0028),
  the same busts beside a chip's name, each naming its carrier in the same cue tag on hover, held
  still, with the chip's reading naming the holders in words; nothing is drawn for a spare copy, and a screen reader hears
  carriers and spares in words; the entries larger the fewer a page holds, one column for three or fewer, two
  above; *The caravan carries nothing.* when empty), Rites & Customs (*Rites* left, *Customs*
  right, only those the run knows, in the catalogue's order, each on a slip with its cut-out and
  words, sized as Items; what a resting place can teach is pictured on the Rest spread; the ones
  chosen for the coming threshold backed in terracotta, with *Chosen for* the challenge's name, and
  on a chip the picker's terracotta diamond), Settings (left: *Settings* on its cartouche, a
  placard *This run* with *Ends the road you are on, and you choose a new crew.*, and the *Begin a
  new run* ticket, which asks first, and at the page's foot the site links *About this experiment*,
  *Legal notice* and *Privacy*, underlined words that open a new tab; right: a placard *Reading* with
  *How the teller tells an encounter*, level with *This run*, and under it a chip holding the pace in
  SC, *One beat at a time* or *All at once*, whose picker (cue *Change*) offers both with a line each;
  then a placard *Sound* with *Music, wind and effects* and a chip *On* or *Off* (cue *Change*) that
  opens the sound's controls; both kept in this browser, `client/src/settings/pace.ts` and
  `client/src/audio/sound.ts`), History (one
  entry per threshold with Gained and Lost and, where the crew took actions at the resting place
  before it, the place's name at the start of a dashed rule and under it each action taken in
  umber italic, a recon's finds indented beneath; each with *Read it again*; the road across the
  foot of both pages while the run is on the road), The End (left: *The City* or *The Road Ends* on its cartouche, the end line, the crew as
  busts in camp-line order, each with one fixed line, Keep the story and Set out again; right: one
  chip per crossed threshold). The prototype's Camp spread is gone (`concept/decisions.md`, "Book structure"), and
  so is its stage wings crew switcher: the crew line on the Crew spread's left page chooses.
- **Folios (removed):** no page numbers, and no running heads but a threshold's name on the left
  of step pages and of the encounter summary (the right page of a step spread has its ribbons
  instead, and the summary's right page none). The foot keeps its ticket on the left
  (*Earlier*) and its action on the right (*Later*, *Go on*, *Read on*, *To the
  Challenge*, Set out). The
  book's order, which only sets which way a page turns: History (oldest first), the Resting place,
  Challenge, the steps, the told page, Crew, Items, Rites & Customs, Settings, the run end; a turn
  from the told page, or from the step whose foot holds *Set out again* after an untold
  threshold, to Challenge, the Resting place or the run end goes forward, since the road going on
  is the story's next page.

### Page turn

One of the game's two animations, beside the nudge of an untouched *Go on* or *Read on*, stronger on
the wait (episodes stay still).

- The leaf is four hinged vertical strips (widths .30, .25, .23, .22 of a page from the spine),
  each nested in the one before and each showing a copy of the page: the old page on the front,
  the next page on the back. The next page waits underneath.
- 900 ms, sampled into 36 keyframes, linear between samples. The spine strip swings
  `90 * (1 - cos(pi * t))` degrees (a soft sine). The outer strips bend by weights .25, .33,
  .42 of `b = (t < .5 ? 34 : 22) * sin(2 * pi * t)`: the free edge lifts first and trails as it
  lands. Perspective `240bu`.
- Shading per strip: a darkening layer whose opacity is `.5 * (1 - cos(angle))` up to 90°,
  graded darker toward the strip's outer edge so the steps read as one curve; a sheen
  `.26 * exp(-((angle - 38) / 16)^2)` that travels across the bend. A soft shadow falls on the
  uncovered page and on the page the leaf lands on, scaled to the leaf's reach and fading with it.
  The leaf's paper carries its half of the gutter's fold shade at its spine edge (one pair of
  custom properties, `--fold-l` and `--fold-r`, draws both), so the fold's shadow turns with the
  leaf and neither vanishes as it lifts nor pops in as it lands.
- Forward (to a later tab) turns the right page leftward; backward mirrors it. Pages are inert
  during the turn; a route that arrives mid-turn waits and runs after. Focus moves to the new
  spread's heading. A turn is per spread, not per hash: from one crew member to another nothing
  turns, the Crew spread's right page is redrawn and focus stays on the figure chosen
  (`spreadKey` in `client/src/book/route.ts`, ADR-0027). A long step's next leaf is a turn of its
  own within one hash, forward to a later leaf and back (*Earlier*) to an earlier one; a beat
  revealed on the open leaf redraws it in place (ADR-0041).
- **Reduced motion:** a 260 ms crossfade instead of the leaf. **Timer fallback:** every wait is
  `animation.finished` or its planned length plus 150 ms, whichever comes first, so the book
  never sticks where animations are paused. No libraries.

## Components

Exact CSS for each is in `references/book-css.md`; the prototype marks each with a banner
comment.

- **Deckled paper shapes.** Every paper edge is a `clip-path: polygon(...)` generated once from
  fixed seeds and stored as `--dk-*` custom properties, so shapes are identical on every load.
  Generators: `rect` (jitter per side), `band` (pointed, notched or flat ends: cartouche, ticket,
  ribbon), `arch` (niches and Set out), `curtain` (swags and legs), `ridge` (dunes), `blob`
  (pools, moon, and the client's own `gift-a/b/c`, the hand-cut blobs under gift badges and
  Items' carrier busts). The client's own outlines (`gift-a/b/c`, `lantern-back`) follow the
  prototype's set in `client/src/book/deckle.ts`. Never `border-radius` or a straight border on
  paper.
- **Placards.** Sand paper with fibre and grain, a deckled clip, a small drop shadow
  (`--sh`), turned −1.2° to 1.2°. `backed` adds an umber or terracotta sheet behind at a
  different angle. Spread titles sit on a pointed cartouche backed in umber. One idea per placard.
  A "paper slip" is a placard: each written-out entry of Items and Rites & Customs, each gift
  with its cost, the wound (torn umber, sand words), a lone scar (its chip instead beside a
  wound, for room) and the carried item on a crew page (the umber `.slip` class is only a
  refusal's).
- **The clickable chip** (everything the player can change: crew slot, stance, item, rite,
  custom). A deckled paper chip, a brass pin at its top-left, a terracotta cut-paper chevron at
  its right. Hover lifts it 2px with a deeper shadow; focus draws a 2px dashed terracotta ring;
  hover and focus show a cue tag above it, an umber chip in 13px sand italic: *Choose who*,
  *Change stance*, *Exchange*, *Change rite*, *Change custom*. Empty slots read in mid italic
  (*Who else steps forward?*, *Add a rite*, *Add a custom*, *no item*, *no stance*). A stance is
  optional: the first card starts with the world's first stance, the others with none, and the
  picker ends with *No particular one*; with none, its cue and title are *Choose a stance*. An empty crew
  slot shows a recessed three-layer arch niche, with no words on the crew pick (`EmptyNiche`), and
  an empty rite or custom slot a small one beside its words. Where an item is
  written out on a slip (a crew page on a wide book), its *Exchange* pick is the bare icon, two
  small curved terracotta arrows pinned over the top right corner of the item's picture (still a
  24px target), with the chip's cue and busy behaviour.
- **Gift badge** (ADR-0028, ADR-0039). On a filled loadout card and a crew pick slot above a
  compact book each of the member's gifts is a bare-icon pick, the badges in a
  row centred along the bottom of the figure, just above the name chip
  (`client/src/crew/CardGifts.tsx`; the owner's pick of 2026-11-29 over badges stacked from the
  figure's top right), its picture on a roughly circular hand-cut sand-paper blob (`gift-a/b/c`,
  taking turns so neighbours differ), about 34–37px.
  Hover and keyboard focus show its tip below it (the gift's name, words and cost; no cue tag);
  pressing it (click, tap, Enter, Space) opens the gift, its picture, words and cost, in the
  page's reading, and pressing again or Escape closes it. It changes nothing, so it opens while a
  threshold is told. The figure lifts on hover, and its gifts and the bandage lift with it, from
  the figure or from a gift.
- **Gifts mark** (compact book only; the owner's decision of 2026-11-29: the row of badges covered
  half or more of a small bust; its look and the Challenge's 860px switch still wait for his word,
  `concept/decisions.md`). On a compact book a filled loadout card and a crew pick slot
  show one bare-icon pick instead of the row (`GiftsMarkBadge`): 26px, at the figure's bottom
  right beside the bust's shoulder, clear of its face, just above the name chip; the first gift's
  picture on its sand blob, and where the member has more than one gift a second blob in tan
  (`--far`) turned behind it, the stack saying there is more. Its cue tag says *Gifts*; pressing
  it opens every gift of the member (picture, name, words and cost, one under the other) in the
  page's reading. It changes nothing, so it opens while a threshold is told, and lifts with the
  figure. The row and the mark are both drawn and switch with the compact layout at 860px on
  every page, the Challenge's included (`whole-only`, `compact-only` and `layout-switch`; ADR-0026).
- **Tip** (ADR-0039). A pick's details, drawn inside it and shown below it on hover and keyboard
  focus, on the cue tag's umber paper with a placard's deckle, sand italic at `clamp(14px, 1.6bu, 18px)` up to 19em wide:
  the name in ochre SC, its words, and a *Cost* where it has one; a screen reader hears it as the
  pick's description. A gift badge's, and the loadout item chip's (its name and description,
  under the chip, its *Exchange* cue tag still above). Every tip's words are reachable by a
  press too (the gift's reading; the Exchange picker's line under its title), so the book still
  has no hover-only information and no second popover; a still placard shows none. The first
  card's tips run right from their pick and the last card's left, clear of the book's edges.
- **Crew pick.** Left: the ten who might sign on as figures on tags in five columns, a pool of
  light and an ochre tag on those picked, and *Draw five at random* under them, which fills the five
  slots with a fresh five at each press, in place of the whole pick (focus stays on it), and starts
  nothing: the run begins only with *Set out with these five*. Right: *The crew
  of five* with its count, then five slots, three over two, each drawn as a loadout card draws a
  member (the full figure, a bust on a compact book, over the name and old trade on the pale tag,
  the gift badges over it, or on a compact book the one gifts mark, and under the tag the item
  they bring, its cut-out beside its name in italic, a bare pick that shows the loadout item
  chip's tip (name and description) on hover and focus, opening above on the second row, and
  opens the same words in a reading when pressed); pressing the figure takes the member off again (cue *Take off*), and an empty slot is
  the niche alone. *Set out with these five* at the foot, saying *Pick three more* (or *Pick
  five*) in its tip while it waits, and once five are picked and the server is still asleep *Wait
  until the camels are loaded*. A wait over a second also shows a note left of the picture, italic,
  `mid`, at the short reading size: *The camels are still being loaded. Choose your five; the road
  opens in a minute or so.* It covers neither the slots nor the picture and moves nothing when it
  goes. Once the five are sent, nobody can be picked or taken off until the server answers.
- **Waiting for the server.** The server sleeps when nobody plays (ADR-0050), and no page says so
  before a second has passed. While a remembered run is opened: *Opening the book…*, centred on the
  empty stage, then under it *The caravan is slow to stir. This can take a minute.* In the book, an
  action waiting on it shows that same line on the umber slip and is given up unsent after three
  minutes, and one that was not taken *That did not reach the caravan. Try it again.* A run that cannot be opened leaves the crew pick with *The
  book could not find your place on the road. Choose a new crew, or reload the page to look again.*
  on its slip. The words blame the caravan or the camels, never a server.
- **Standing icons** (`Flags` in `client/src/book/paper.tsx`, `Flag = 'wounded'` in
  `client/src/book/names.ts`): one icon, the cut-paper bandage for a wound, drawn the same on a
  loadout card (top left of the figure), by a figure's feet at its right in the Crew lineup (just
  over the status tag, clear of what a member holds), in the Crew spread's right-page header and
  in the who-picker. Decoration only: the words beside it say the same (`flagWords` on a card,
  and in the Crew header less what its status word already says, the lineup tag's status and
  first wound, the who-picker's line).
- **Pickers.** A pasted sand placard popover, 15px, up to 23em wide, placed below, above or
  beside its anchor and kept on screen (re-placed on resize). Options show a 30px cut-out or a
  small diamond; the chosen one has a terracotta diamond; disabled ones fade to .45 and cannot be
  chosen. Arrows, Home, End and Tab move within it; Escape closes and returns focus. The loadout's
  who-picker gives each member's old trade and status (*fresh*, or *wounded ·* their wounds), fades
  a member already on another card to .55, still choosable (choosing moves them, and the cards
  swap), adds *on another card* to their line, and flags who is wounded with the bandage beside
  the picture; under that line stand the member's gifts side by side, each its picture, its name in
  terracotta and what it gives, on a picker up to 44em wide with larger figures; on a small screen
  (up to 1000px wide or 600px tall) the gifts' names alone (`client/src/challenge/OptionGifts.tsx`;
  the owner's wish of 2026-12-31, to be tried). The rite and custom pickers offer only those the crew know, each with its cut-out,
  as the item pickers do. **Taking an action at a resting place** is a chain of these pickers on
  the action's button, one choice at a time (`client/src/rest/restPicker.tsx`, its steps in
  `restFlow.ts`): *Paid with* (each kind of spare once, with its cut-out and *from the spares*,
  then every item a walking member carries, one line per carrier, with the carrier's picture and
  *carried by <Name>*; the player picks whose hand empties, ADR-0038) always asks for an action
  that costs an item, even with one thing to pay with, so no single press spends an item unseen;
  then *Whose wound* (*<Name>: <wound>*, with the member's picture) for a tend of one, or
  *Learn which* (the rites and customs it teaches that the crew do not know, each with its cut-out
  and *a rite* or *a custom*) for a learn. Any other choice with one option is made without
  asking; the last choice sends the action, an action that needs none is sent at once, and Escape
  anywhere sends nothing. A refusal shows on the umber slip at the right page's foot.
- **Confirming picker.** A step that cannot be undone asks first, in the same picker with a
  title and two options, the safe one first and focused: *Begin a new run* on the Settings spread
  opens *End this run?* with *Keep walking this road* and *End it and choose a new crew*.
- **Readings.** The picker's placard holding words to read and nothing to choose
  (`client/src/book/Reading.tsx`): 30em wide, its words at `clamp(15px, 1.5bu, 20px)`, focus
  inside, scrolling within itself only when taller than the screen, and open while a threshold is
  told. Long reading never scrolls in a page; it opens from a chip with the cue *Read*: *What the
  crew said* on the told spread on any book, where its lines are too long for a compact page (each
  beside the speaker's bust in the reading too), a gift from its badge on a loadout card or crew
  pick slot, and on a compact book all a
  member's gifts from their gifts mark (each with its picture, as the Crew spread draws it,
  `client/src/crew/EntryReading.tsx`), the *Scars* (two or more) on the Crew spread on any book, *The crossing* (with an italic count line,
  *1 gained · 2 lost*) on the told spread on a compact book only,
  and, on a book narrower than 1100px only, *What the crew know* (with an italic count line) on
  the Challenge spread, *Heard of the road ahead* (with its count line) and *What each does*
  on the Resting place, each *Gift*, the *Wound* and a lone *Scar* by
  name and the item's description on the Crew spread and every entry of
  Items and Rites & Customs (a chip with its cut-out and name), and, on a compact book only, *The
  whole crossing* (with an italic line on what the page leaves out) under a busy History entry,
  which keeps there only its name and threshold, its Gained and Lost lines cut to one line each
  and who stayed behind
  (`client/src/history/busy.ts`). A wider book writes those out on the page
  (`client/src/book/Article.tsx` for an entry; ADR-0026).
- **Controls.** The picker's placard holding things to set, which stays open while they are set
  (`client/src/book/ControlsPopover.tsx`). Tab moves among them; past the last one, or on Escape, it
  closes and focus returns to its chip. The sound's (`client/src/settings/SoundControls.tsx`): *Sound*
  in SC with a tag *On* or *Off*, ochre while on, its brass pin on the side it was put to; then *Music
  and wind* and *Effects* in italic, each a deckled strip of `far` paper with a brass pin that slides
  on it and its volume beside it, 0 to 10, where 0 reads *off*. Never the browser's own slider or a
  rounded track.
- **Rest action** (each action at a resting place, on the Resting place's right page;
  `RestActionButton` in `client/src/book/controls.tsx`, keeping the prototype's `.watch-act`,
  `.wa-*` classes). A double frame, umber outside and ochre inside, a dashed stitched border,
  terracotta lozenges in the corners, and the lantern cut-out hanging off its left edge. Title in
  SC, cost in italic: *free* or *an item*, and where it is not offered why, after a dot: *an item ·
  nobody wounded*, *free · none left*, and likewise *the stay is over*, *the crew have set out*,
  *all of it known*, *nothing to pay with* (no spare, and nobody walking carries anything;
  `client/src/rest/words.ts`). Not offered, it is `aria-disabled`
  and opens nothing: frame and lantern fade to .55 and the lantern greys. Once taken, a pale
  *taken* tag on a brass pin sits over the frame's bottom right corner, unfaded while the frame
  fades, and dips at most a hair below the frame: hung lower, it covers the first line of what the
  action does and, on a compact book, the top of the action below. One that opens a picker first
  says so (`aria-haspopup`).
- **Set out.** The grandest button: a picture of the caravan setting off (`book/set-out.webp`:
  two laden camels and three walkers turned to the road), the picture itself the button, over a
  small caption on a terracotta ribbon in sand SC, turned −1.5°; bottom right of the
  challenge's right page, and *Set out with these five* on the crew pick. Hover lifts it;
  disabled fades its picture and caption to .62, and why it waits shows unfaded in the pick tip's
  look above it at its right, on hover, keyboard focus or a tap (gone on blur or after 4 s):
  *Choose who steps forward*, *Halima stayed behind*,
  *Wait until this threshold is told*, *Pick three more*, *Wait until the camels are loaded*.
  Nothing else looks like it.
- **Plain actions** (Read on, *To the Challenge*): a single ochre ticket, notched left and pointed right. Ordinary
  actions stay plain so the adorned ones keep their weight. The told foot's *The road goes on*
  (and *Set out again* after an untold threshold) is the same ticket, larger, and so is every
  state of a step's foot, its *Go on* and *Read on* with the tapping hand at their left.
- **Consequence cards.** Kind is shown by paper, never by a grade word. Good: pale paper with a
  rounded sage rule inside and an olive sprig laid over its corner. Bad: torn umber paper, sand
  text. Grave: torn soot paper with a red wax seal. Under it, *Gained:* in sage or *Lost:* in
  terracotta, then the story's words. History entries repeat this with a sage diamond for gains
  and a terracotta cross for losses.
- **Crew state as shapes.** Stepping forward or hovered: a pool of light under the feet. Wounded:
  the figure's own sling and staff, and the bandage icon beside it. Stayed behind (Crew spread only): the
  figure a grey shade of itself in its old place, with no light, glow or icon even when chosen, its tag a
  little faded; the right page says *stayed behind at {threshold}* and leaves out *Carries*. Status words are
  lowercase italic: fresh, wounded, stayed behind. (Weary and Spent, a seated figure behind a cake of salt, retired with
  ADR-0029, and On watch, an ochre name tag with the lantern, with the night, ADR-0030; the
  prototypes still draw them.)
- **The camp road.** A band across the foot of both History pages while the run is on the road,
  at the same height on both, above the foot's tickets (*Earlier*, *Later*),
  shorter on a narrow book: an SVG road with a hand-cut wobble (`#rough` filter), umber edge, far tan behind the
  camp and ochre ahead, a dotted track. Wells are dots (past: umber; ahead: sand ringed in umber),
  a resting place a tent glyph over the well it follows, labelled *resting place* in umber italic
  while ahead; a reached one is the tent alone, unlabelled on the page and named only to a screen
  reader, since the wells behind sit too close for a label and the book has no hover-only tooltip
  (ADR-0028). The camp is a fire glyph with an ochre *You camp here* placard, *at {place}* under it
  while the crew stand at a resting place (on a compact book named only to a screen reader, never a
  hover hint: the Rest spread's cartouche names it); the next threshold the arch ornament with its name; the
  city a silhouette with *its gates close at the new moon*. (The prototype's fork, two named
  placards with one-line hints, is not on the game's road.)
- **The wait before the first beat.** Step 1's spread before its first beat, held still. Left:
  the challenge's name on its cartouche, its opening on a placard with the drop cap, the rite and
  customs committed as small ochre ribbons, the challenge's passage for the wait on its own italic
  placard (on a compact book a *While they wait* Read chip, *the crew at the threshold*, opening
  it), and *The crew step up…* (after a retold telling, *The teller loses the thread, and begins
  again.* above it). Right: the challenge plate on its stage, centred on the page at the size its
  art has filling the page's width, with the members sent forward standing as cut-outs at the
  stage's lip, each on a pale caption chip with name and any stance. After a reload the loadout is gone, so the crew and ribbons are too.
  It stays until the player goes on, whatever arrives (ADR-0072). At the right page's foot a disabled ticket
  reads *The teller begins…* in italic; once the first beat is there it is *Go on* with the tapping hand, on a
  terracotta sheet turned behind it (`.plain.ready`) in a lantern's glow, brought on screen where a phone cuts
  the book's foot off, and it lifts twice, about 6px, every 2.4 s from 2 s on (none under reduced motion);
  the left page's last line is then *The teller is ready.* No other ticket has the sheet or the glow.
- **Re-reading.** A crossed threshold's episode in the live step and told spreads, told whole at
  once, nothing waiting on a tap, under the History tab, turning forward from its History spread;
  a tap, *Go on* or Space turns to a long step's next leaf, then *Read on* as live, and *Back to
  History* in place of *The road goes on*. While it loads, one plain placard: *The pages are
  turning…*.
- **The run end's roll and road.** The roll: each crew member as a small bust in camp-line order
  beside one line, *<Name> walks in at the gates.*, *<Name> still walks.*, or in mid italic
  *<Name> stayed behind at <threshold>.* (never a death). The road: one clickable chip per
  crossing (pin, chevron, cue *Read it again*) with its ordinal in italic, its name in SC, and a
  sage diamond per gain and a terracotta cross per loss, nothing written out; eight fit a compact
  page.
- **Keeping the story.** In the run end's foot, *Keep the story* in the left slot, a plain ticket like
  *Set out again* beside it (on a compact book both with less padding, so that they fit). While it
  saves it reads *One moment…*, disabled. Then a sand placard above the foot, where a slip would lie,
  says for 8 seconds that the story is saved; if anything failed, the umber slip says that nothing
  was. Both sentences are the world's.
- **The kept page.** The file itself is no book: one upright column on sand, up to 42em wide, in the
  look's colours and two faces, type from 16px, words in soot, mid or umber, terracotta only for drop caps
  and marks. No script, no curtains, no deckled edges; it has to read well on a phone held upright
  and in print.
- **Lanterns = actions left** (`Lanterns` in `client/src/book/paper.tsx`). At the head of the
  Resting place's right page, hung at staggered heights and slight tilts on an umber deckled
  backing (`lantern-back`), one lit lantern with a strong warm glow for each action the visit
  still allows, then one grey unlit lantern for each taken, and no label, count or limit line
  beside them: the accessible name gives it (*2 of 3 actions left*), and the foot chip's *up to
  three* the limit. Smaller on a compact book.
- **Missing art.** A picture the world has no file for is drawn: a stand-in for its kind of thing, cut from
  the same papers (`client/src/world/standIns.tsx`), that names no world (ADR-0061): a figure with
  the member's initial, a tied bundle for an item, a star for a gift, a bowl for a rite, a knot for a
  custom, an open doorway for a challenge, a table with a lamp for a resting place. Its colours are
  the palette's names (`var(--umber)`), so it follows a world's own. To draw one: torn sheets from
  `cutPaper.tsx`, back to front, each with its light edge at the upper left; no outlines, no
  gradients. A page asks for a picture by kind and id and never handles a missing one itself. An
  empty slot is a niche. Never a grey box or a broken image.

## Imagery

- Every picture is an **isolated cut-out on a transparent background**: irregular silhouette, no
  frame, no box, no background. The stage behind it (sky, dunes, floor, arch) is built in CSS
  paper layers, so pictures never sit in rectangles.
- The generator bakes a soft halo into the alpha; the `#cut` SVG filter
  (`feFuncA slope 3.5 intercept -2.3`) trims it to a crisp paper edge, and a drop shadow follows
  the silhouette. Apply both to every cut-out.
- Three or four paper depths, faint fibre, torn deckled edges, small soft shadows between
  layers, light from the upper left. Terracotta is the only accent; no outlines, no gloss, no
  gradients, no text, never pure black. Night is umber paper with a sand crescent and stars,
  never blue: the palette has none, so a description asking for an indigo sky gets umber.
- A working salt caravan: plain labourers' clothes and headwraps, camels, wells, ropes, salt
  cakes. No palaces, onion domes, sultans, genies or magic lamps; spirits are only "the unseen".
- **Pictures carry mood, never clues.** A challenge plate shows only the challenge's fixed core,
  never a rolled part; a tableau shows what already happened.
- Each crew member is known by outline and props (Musa's sling and staff, Halima's camel, Nour's
  tablet and cord, Selma's rope and jar, Farida's striped cloth). Keep their props in every
  picture of them.

## Image generation

Generate only when the owner asks for art (each call is paid; `generate-image` holds the budget
rules). Every image so far has this **style block** first in its prompt, verbatim: `picture_style` in
`worlds/salt_caravan/book.yaml`. Another world's pictures take that world's own `picture_style` and none
of the references below, which show the desert; `npm run world -- prompts <world>` writes their prompts.

Then one subject sentence from the templates below, always with `-b transparent` and one `-i`
reference from `assets/paper/`. WebP references are fine: the script re-encodes them.

```
~/.claude/skills/generate-image/venv/Scripts/python ~/.claude/skills/generate-image/scripts/generate_image.py \
  "<style block> Subject: <subject>" <scratchpad>/<name>.png \
  -s <size> -b transparent -i D:/projects/worlds-into-games/.claude/skills/worlds-into-games-style/assets/paper/<reference>
```

| Subject type | Size | `-i` reference | Subject template |
|---|---|---|---|
| Crew figure | 1024x1536 | `crew-selma.webp` (or the crew member's own figure when redrawing them) | A full-length standing figure of `<name>`, `<age, build>`, `<role>` of the salt caravan, in `<plain clothes and headwrap>`, holding `<their props>`, `<a pose that shows their gift>`, standing on a small torn scrap of ground. |
| Item | 1024x1024 | `item-camel-bell.webp` | A single `<item>`: `<material, size, wear>`, shown whole and slightly turned, as if lifted off the page; no hands, no ground. |
| Rite or custom | 1024x1024 | `tableau-pouring.webp` where the description has figures, else `item-camel-bell.webp` | A small emblem for a caravan `<rite \| custom>`: `<its picture.description, whole>`, drawn as one compact cut-out group, figures small and plain in labourers' clothes, any sky or dunes only as a torn scrap behind them; no frame. These show at about 57px on a wide book and 22px on a chip, so one clear subject, distinct in outline from its neighbours on the spread. The first twelve (2026-11-28) came back as busy scenes with wells and caravans, which the style block's "desert of wells" invites. What worked on the redo: an object-only description as "a still-life emblem with nobody in it" ending "objects only: no people, no figures, no hands, no faces, no landscape, no sky, no wells, no camels"; figures as "two figures only, large in the picture", headwraps not hats; and after the subject, "Use the reference image for its cut-paper style, palette and finish only, not its subject." |
| Gift emblem | sheets of nine at 1536x1536 or six at 1536x1024, cut apart; a redo alone at 1024x1024 | `item-whistle.webp` | Style block, then "Subject: a sheet of `<n>` separate small still-life emblems in a `<3 by 3 \| 3 by 2>` grid, wide clear transparent space between them, each wholly inside its own cell, no grid lines, no labels, no numbers, no text", the cells in reading order by row, then "Each emblem is one object or small group only: no people, no faces, no full figures, no landscape, no ground strip, nothing that is not named for its cell", then the reference sentence. Not the blanket "no hands, no camels, no wells, no sky": each cell names exactly what it may show. Cut each cell at the transparent gap nearest its line, trim to the firm alpha, pad square, 512x512 WebP quality 90, `gifts/<trait id>.webp`. They show at 22–26px on a loadout card, so one compact object: on the first sheets (2026-11-28) a camel's head came back as a horse's (redone as a whole kneeling camel) and five camels in a straight file read as a dotted line at 22px (redone along a tight curve, the nearest largest). About $0.11 a sheet, $0.07–0.09 a single. |
| Favicon | 1024x1024 | `item-camel-bell.webp` | A single laden camel in profile, umber, salt cakes roped on its back in sand and one terracotta saddle cloth, standing on a round torn disc of sand paper that fills the picture; bold simple shapes that read at sixteen pixels. Made into `client/public/favicon.ico` (16, 32, 48), `favicon-192.png` and `apple-touch-icon.png` (180, on a sand square, since iOS fills transparency black); the opaque disc reads on light and dark tabs. |
| Challenge plate | 1536x1024 | `lender-of-shade.webp` | `<The challenge's fixed core: place, being, hazard or rite>` as one staged set piece with `<its always-true signs>`; low dune layers behind; no crew. |
| Scene vignette or tableau | 1536x1024 | `tableau-pouring.webp`, plus the crew figures who appear | `<Who>` `<doing what>` at `<place>`, each with their own props, on a ground strip with a few far dune layers, the whole scene an irregular torn-edged island. |
| Resting place | 1536x1024 | `camp-wild.webp`, not `tableau-pouring.webp`: the places stand on the camp's stage, under its moon | A resting place on the caravan road, `<the place's picture description as a scene>`, on a ground strip with a few far dune layers, the whole scene an irregular torn-edged island like a stage set. Then "Use the reference image for its cut-paper style, palette, finish and island shape only, not its subject." Saved as `places/<place id>.webp`. The six (2026-11-28) were all accepted from the first call, about $0.43 by the budget tool. |
| Wide frieze | 3072x1024 | `frieze-caravan.webp` | `<A procession or landscape>` in a long low strip, figures small, torn top and bottom edges. |
| UI ornament or token | 1024x1024 (arch 1536x1024) | `ornament-arch.webp` or `token-watch.webp` | A `<ornament>` in layered cut-paper fretwork, symmetrical, front-on, umber, mid-brown and ochre with terracotta dots. |

After generating: look at it (no background, nothing cropped, no text, no pastiche), convert to
WebP at quality 90 with alpha kept (the `edit-image` skill converts formats), and save it as
`worlds/salt_caravan/pictures/<crew|items|gifts|rites|customs|challenges|places>/<content id>.webp`, or
under its name in `book/` (the `BookPicture`s of `client/src/world/pictures.ts`). The client finds it
there; there is no list to add it to. Copy it into `assets/paper/` only when it should become a new
reference.

## Tone of voice

Short lines, large type, one idea per placard. The words are the story's, taken from the content
files; the interface never invents game facts and never shows a grade.

| This | Not that |
|---|---|
| The tree drinks, and its shade spreads deep and cool. The crew rest out the noon. | Success! +1 Rest. |
| *Lost:* Musa came up with an echo in his ear. | Musa took 1 wound (Setback). |
| *an item · nobody wounded* | Cost: 1 item (no valid target) |
| *Who else steps forward?* | Select unit |
| *Tended Musa’s Torn Sole, paying the Coil of Palm Rope.* | Musa healed (−1 Palm Rope) |
| wounded · Torn Sole | Wounded (-1 move) |
| Ask Leave Aloud · We pour the first water | Ritual 2 · Custom slot A |
| the unseen | djinn, demons, spirits of the sands |

- **Theatrical restraint:** a staged moment, lit from the side, held still; no melodrama.
- **Handmade:** things are cut, tied, poured, carried; labour you can feel, not slick UI talk.
- **Crew warmth:** a wounded walker keeps their sling and staff; we notice and say so plainly,
  without sentiment.
- No grade words anywhere a player looks (success, triumph, mixed, setback, catastrophe), and
  the book never narrates a death.

## Sound

The owner picked the sounds and the music (`concept/decisions.md`, "Sound and music"). How they are
played: ADR-0057, ADR-0058 and ADR-0063; the files: `.context/development.md`, "Sound".

- **Effects are paper, labour and the place itself:** a page turned, a chip set down, a spoon on a pot, a
  camel bell, salt creaking over mud. Short and small, never a fanfare: a gain is two rising notes, a
  grave loss one deep drum. An encounter's sound uses only what is always true of the place, so it
  gives no clue.
- **Music** may play with the Arabian Nights, which pictures and words never do. *Caravan of Nights*, the
  lively one, on the crew pick, the Challenge and The End; *Thousand and One*, the quiet one, on
  encounters, re-readings and resting places. Pages one only looks something up on change nothing. One
  gives way to the other over about three seconds, and neither starts again from its beginning. A
  quiet wind runs under both.
- **When something sounds:** each page that turns; each choice made; setting out; a crew member who steps
  forward; a threshold's encounter when it first lies open; a step's gain, loss or grave loss when its
  card first lies open. Never on a second look, and never on re-reading.
- **Rare stays rare:** one crew member's sound at most once in 3 minutes, any two at least 10 seconds
  apart.
- **Never the only carrier.** Whatever a sound says is on the page too, so the game loses nothing with
  sound off. No sound before the player's first click or key press, and none from a hidden tab.

## The poster look

`look: poster`, the heist's: a film poster at night, bound as a book. Midnight pages crossed by a beam of light, big
plain angular shapes with straight cuts, flat shadows moved down and to the right without a blur, tall capitals
(Staatliches) over a plain serif (Spectral). It holds no word or picture of the heist, so any world may pick it.

- **What holds in every look:** the layout, the components and what each does, the sizes of type (but for a
  title's), 13px as the smallest, the page turn, no other animation, cut-out pictures that stand free, one accent.
- **What is paper's alone:** torn edges, curtains, the little stage around a picture, the moon over a camp, the title's backing, brass and
  wax, warm shadows, "never a gradient".
- **Light:** full beams only on the Challenge, where every word lies on a paper of its own. Any other page is calm:
  one broad beam a tone lighter. A beam also marks who steps forward, is picked or is shown.
- **Words** take their colour from the paper they lie on (ADR-0067). A new paper gets a block in `grounds.css`
  with its five inks, which a test holds to 4.5 to 1. Never a light word on ochre.
- **Only paint** goes into `spreads.css`, no size or padding outside a container query but those its head names: it comes after every
  spread's styles, and so would beat the small books' measured fits.

## Avoid

In the poster look too, but for the edges, and for gradients, which draw its beams.

- Arabian Nights pastiche (but for the music): palaces, onion domes, minarets, sultans, courts, scripture, genies,
  magic lamps, flying carpets, jewelled turbans.
- Imitating any known silhouette film, animator or illustrator.
- Pure black, anywhere.
- Boxes, frames or rectangles around pictures; pictures with backgrounds.
- Gradients or gloss on paper. Gradients are only for light and metal: the gutter shadow, the
  lantern glow, brass pins, the wax seal, the page-turn shading and cast shadows, the Set out
  tassels.
- Straight borders and rounded rectangles on paper; random shapes that change per load.
- Clickable things that look like plain text, or plain things that look adorned.
- Animation other than the page turn, the nudge of an untouched *Go on* or *Read on*, and small
  hover lifts.
- Text below 13px.

## Where things live

| What | Where |
|---|---|
| Approved prototype (the canonical design) | `.claude/skills/worlds-into-games-style/prototypes/wings.html` |
| CSS excerpts and page-turn code | `.claude/skills/worlds-into-games-style/references/book-css.md` |
| Style explorer (how the look was chosen) | `.claude/skills/worlds-into-games-style/style-explorer.html` |
| Generation references, WebP with alpha | `.claude/skills/worlds-into-games-style/assets/paper/` |
| Founding reference: the layered paper theatre image the owner chose the direction from (opaque, not a cut-out) | `.claude/skills/worlds-into-games-style/assets/layered-story.png` |
| Salt Caravan's pictures, by content id | `worlds/salt_caravan/pictures/`; the overview's own copies in `client/public/overview/` |
| Which picture shows a thing, the component that shows it, and the drawing where there is no file | `client/src/world/pictures.ts`, `client/src/world/Picture.tsx`, `client/src/world/standIns.tsx` (its papers in `cutPaper.tsx`, their torn edges in `torn.ts`) |
| Colour and font tokens | `client/src/index.css` (`@theme`); the inks and the two faces a look may change at the top of `client/src/book/book.css`; fonts self-hosted from the `@fontsource` packages, imported by each look |
| The looks, of which a build holds one (ADR-0066) | `client/src/looks/paper/index.ts` (its fonts); each look's `index.ts` also names the two `faces` of the kept page; `client/src/looks/poster/`: `type.css` (faces, set no wider than IM Fell), `grounds.css` (papers and their inks), `spreads.css` (shapes, shadows, light), `outlines.ts` (straight cuts); `client/src/looks/contrast.test.ts`; its ten colours in the server's `content/book.py` |
| The client's stylesheet, the prototype's CSS ported (ADR-0024), with the tokens and the rules spreads share | `client/src/book/book.css` |
| A spread's own styles, imported by its component (ADR-0035) | `client/src/crew/crew.css`, `client/src/book/articles.css` (Items, Rites & Customs and the entry written out), `client/src/rest/rest.css`, `client/src/settings/settings.css`, `client/src/challenge/challenge.css`, `client/src/episode/episode.css` (step, told and wait pages), `client/src/history/history.css`, `client/src/start/crewPick.css`, `client/src/end/end.css`; what the Challenge's cards share with the crew pick's slots, the standing icons (`.flags`) and the one bust crop (`.bust`) stay in `book.css` |
| Deckled edges, generated once before the first render | `client/src/book/deckle.ts` |
| The note on a phone held upright | `client/src/book/UprightNote.tsx`, `client/src/book/uprightNote.css` |
| Page turn: the component, and its numbers as pure functions | `client/src/book/PageTurn.tsx`, `client/src/book/turn.ts` |
| The Challenge spread, its loadout cards, its rite and custom slots, and *What the crew know* on its left page (the recon finds it shares with *Heard of the road ahead*) | `client/src/challenge/ChallengeSpread.tsx`, `client/src/challenge/LoadoutCard.tsx`, `client/src/challenge/PrepCard.tsx`, `client/src/challenge/WhatTheCrewKnow.tsx`, `client/src/rest/ReconFinds.tsx` |
| The Resting place spread, *Heard of the road ahead*, an action's picker chain, and its words (cost, why not offered, History's lines) | `client/src/rest/RestSpread.tsx`, `client/src/rest/HeardAhead.tsx`, `client/src/rest/restPicker.tsx` (steps in `restFlow.ts`), `client/src/rest/words.ts` |
| The rest action and the lanterns | `RestActionButton` in `client/src/book/controls.tsx`, `Lanterns` in `client/src/book/paper.tsx` |
| The Crew spread (the crew line, and the member chosen on it) | `client/src/crew/CrewSpread.tsx` |
| One mark or carried item read as an entry (on a crew page, in its readings, from a gift badge or the gifts mark) | `client/src/crew/EntryReading.tsx` |
| Favicon: the tab icon, the 192px icon and the apple touch icon, linked in the HTML of the overview and the legal pages, and copies of the three for the game, linked by `client/world/head.ts` | `client/public/favicon.ico`, `client/public/favicon-192.png`, `client/public/apple-touch-icon.png`; `worlds/salt_caravan/pictures/icon.ico`, `icon.png`, `icon-touch.png` |
| Items, Rites & Customs, and the one entry both draw (whole, or a *Read* chip); an item's carriers mark | `client/src/items/ItemsSpread.tsx`, `client/src/rites/RitesSpread.tsx`, `client/src/book/Article.tsx`, `client/src/items/Carriers.tsx` |
| The crew pick | `client/src/start/CrewPickPage.tsx` |
| The wait, and the step and told spreads (live and re-read); the step counter's ribbons; the quiet slip; the told page's crossing and what the crew said | `client/src/episode/EpisodeSpreads.tsx` (the wait in `TheWait.tsx`, the plate's stage `PlateStage` in `parts.tsx`), `StepRibbons` and `QuietCard` in `client/src/book/paper.tsx`, `client/src/episode/TheCrossing.tsx` (lines from `crossing.ts`), `client/src/episode/WhatTheCrewSaid.tsx` (its compact fit counted in `said.ts`) |
| A step's beats revealed by tap: a page's column of beats and the probe that measures them; what was measured and where each beat lands; the reader's place, its cues and keys, and the reading pace it follows; focus kept as a foot's ticket gives way; what the live region says; the tapping hand and the nudge | `client/src/episode/BeatColumn.tsx`, `client/src/episode/measures.ts` and `pack.ts`, `client/src/episode/reveal.ts` and `useReader.ts` (inputs and `useGoOn` in `advanceInput.ts`), `client/src/settings/pace.ts`, `client/src/book/carriedFocus.ts`, `client/src/episode/announce.ts`, `TapGlyph` in `client/src/book/paper.tsx` and `Ticket`'s `nudge` in `client/src/book/controls.tsx` |
| A pick's tip, the piece tip a loadout card's item, a crew pick slot's item and the rite and custom slots share, Set out's tip, and the bare picks (gift badge, gifts mark, a slot's item, carrier bust, Exchange arrows) | `TipWords`, `PieceTip`, `SetOut`, `GiftBadge`, `GiftsMarkBadge`, `ItemBadge`, `CarrierBadge`, `ExchangeIcon` in `client/src/book/controls.tsx` |
| A member's gifts over their figure on a loadout card or crew pick slot (the row of badges, or the compact book's one mark) and the readings they open | `client/src/crew/CardGifts.tsx`, `client/src/crew/giftReading.tsx`, `giftsMark` in `client/src/crew/marks.ts` |
| Re-reading a crossed threshold | `client/src/history/PastSpread.tsx` |
| The Settings spread; *Begin a new run* and its picker; *Reading* and the pace it keeps; the tab's gear | `client/src/settings/SettingsSpread.tsx`, `client/src/settings/BeginAnew.tsx`, `client/src/settings/pace.ts`, `client/src/book/Tabs.tsx` |
| The sound's controls, the site links, and the gear as a button where there is no Settings tab; the popover that holds controls | `client/src/settings/SoundControls.tsx`, `client/src/settings/SiteLinks.tsx`, `client/src/settings/GearButton.tsx`, `client/src/book/ControlsPopover.tsx` |
| Sound: Salt Caravan's files by content id, the book's own, the player with its seam for a loop, which track plays, what sounds on first sight, how often, and the settings | `worlds/salt_caravan/sounds/`, `client/src/audio/shared/`, `client/src/audio/` (`files.ts`, `player.ts`, `seam.ts`, `track.ts`, `moments.ts` with `useBookSounds.ts`, `pacing.ts`, `sound.ts`) |
| The overview and the legal pages, which this kit does not cover | `client/index.html`, `client/imprint/`, `client/privacy/`, `client/src/site/` |
| The run end spread, and how a run's end is said | `client/src/end/EndSpread.tsx`, `client/src/end/ending.ts` |
| Keeping the story: where a saving stands; what is gathered and saved, with the pictures made small; the kept page and its styles | `client/src/end/useKeepStory.ts`; `client/src/end/keepStory.ts`, `client/src/end/embed.ts`; `client/src/end/keptPage.ts`, `client/src/end/keptPage.css` |
| Product decisions behind the look | `concept/decisions.md` |

### Reference assets

| File | Subject | Game art |
|---|---|---|
| `crew-farida.webp`, `crew-halima.webp`, `crew-musa.webp`, `crew-nour.webp`, `crew-selma.webp` | Crew figures, 1024x1536 | `crew/<id>.webp` |
| `item-camel-bell.webp`, `item-lute.webp`, `item-palm-rope.webp`, `item-salt-cake.webp`, `item-tally-cord.webp`, `item-waterskin.webp` | Items, 1024x1024 | `items/copper-camel-bell`, `three-string-lute`, `palm-rope`, `cargo-salt-cake`, `tally-cord`, `well-water-gourd` |
| `item-whistle.webp` | Musa's work whistle, a trait emblem, 1024x1024 | `gifts/musa-work-whistle.webp` |
| `lender-of-shade.webp` | Challenge plate, 1536x1024 | `challenges/lender-of-shade.webp` |
| `tableau-pouring.webp` | Episode tableau, 1536x1024 | none: the game shows no tableaux |
| `camp-wild.webp` | Camp vignette, the wild camp, 1536x1024; the resting places' reference | `book/camp.webp` |
| `frieze-caravan.webp` | Wide frieze, 3072x1024 | `book/company.webp` |
| `ornament-arch.webp` | Stage arch ornament, 1536x1024 | `book/arch.webp` |
| `token-watch.webp` | Hanging lantern (the prototype's watch token; in the game an action left at a resting place), 1024x1024 | `book/token.webp` |
