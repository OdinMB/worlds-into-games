---
name: narrative-rogue-style
description: >
  Visual identity and voice for "Who Goes Through" (narrative-rogue), the Paper Proscenium
  storybook look of The Salt Caravan. Consult this skill BEFORE creating or changing any visual
  or written asset for this game: UI screens, components and page layouts in client/, the book
  and its page turn, cut-paper illustrations and cut-outs (crew, items, challenge plates, scene
  vignettes, ornaments), image-generation prompts, marketing or social images, and any
  player-facing copy in the book's voice.
user-invocable: true
---

# Who Goes Through: Paper Proscenium

## The direction

The game is a storybook held open on a desk. Every spread is a toy-theatre stage made of
layered, tinted handmade paper: umber nearest, mid-brown and far tan behind, a sand sky, one
terracotta accent. Pictures are cut-outs that stand free on the stage and never sit in
rectangles; words are printed in IM Fell on torn paper placards pasted slightly askew; anything
the player can change is a pinned paper chip that plainly invites a click. Nothing moves except
the page itself, which turns like real paper. The mood is theatrical restraint about a working
salt caravan in a desert of wells: labour, debt, courtesy to the unseen, never Arabian Nights
pastiche. Owner's decisions behind this: `concept/decisions.md`, entries "Book look: Paper
Proscenium", "Page turning is animated", "Presentation", "Book structure" and "One item per crew
member" (the earlier "Look" entry's black silhouettes are replaced by tinted layered paper).

**Canonical reference:** `prototypes/wings.html` is the approved design, the owner's pick of four
crew-switcher variants. Its CSS and markup are the source of truth for layout, components and
motion; long excerpts are in `references/book-css.md`. Open it with any static server from the
skill folder; routes are `#challenge`, `#turn`, `#camp`, `#crew-<id>` and `#history`.

## Palette

| Token (prototype / client) | Hex | Role |
|---|---|---|
| `--umber` / `umber` | `#3A281E` | Nearest paper layer, cover, frames, title backing, bad consequence |
| `--mid` / `mid` | `#7C5A3C` | Middle layer, curtain swag, labels, running heads, secondary text |
| `--far` / `far` | `#B08A5E` | Far layer and dunes, the road behind, the History tab |
| `--sky` / `sand` | `#EFDDBC` | Sky, placards, chips, text on dark paper |
| `--ochre` / `ochre` | `#E2B57A` | Horizon, tabs, watch-job frames, "You camp here", the road ahead |
| `--terra` / `terracotta` | `#B4532A` | The only accent: active tab, curtains, Set out, chevrons, drop caps, focus rings, "Lost" |
| `--kraft` / `kraft` | `#DCC39A` | The page itself |
| `--soot` / `soot` | `#2C1F16` | Body text, grave consequence; the darkest colour anywhere |
| `--sage` / `sage` | `#6F6B3C` | "Gained", the good consequence's rule and sprig |
| `--pale` / `pale` | `#F4E8CC` | Good consequence paper, name chips, crew-card chips |

Supporting paper tints used once each: desk `#E4CFA9`, page beds `#B7976A` and `#CBAE80`, crew
card `#E0C495`, second placard `#E9D3AC`, empty chip `#CFB386`. The client's Tailwind `@theme`
(`client/src/index.css`) holds all ten colours, `sage` and `pale` included; the client's
stylesheet defines the prototype's names from them (`--umber: var(--color-umber)`), so the
palette lives in one place.

Rules: never pure black (shadows use warm `rgba(30,18,8,…)` or `rgba(44,31,22,…)`); terracotta
marks one thing per area, not decoration; paper is flat tint plus texture, never a gradient.

## Typography

Three free Google Fonts, loaded in `client/index.html`:
`IM+Fell+DW+Pica:ital@0;1`, `IM+Fell+English+SC`, `IM+Fell+English:ital@0;1`. Fallback
`'Iowan Old Style', Georgia, serif`. Client tokens: `font-fell`, `font-fell-sc`, `font-pica`.

Sizes scale with the book: `bu` = 1% of the book's width (`1cqw`), clamped to a floor and a cap.

| Role | Face | Size |
|---|---|---|
| Spread title (challenge, camp, crew name) | Fell English SC | `clamp(19px, 3bu, 44px)`, line 1.04 |
| Entry or trait name | Fell English SC | `clamp(16px, 2.1bu, 31px)` |
| Reading text, openings, consequences | Fell English | `clamp(14px, 1.75bu, 25px)`, line 1.28 |
| Short reading text, lists, beats | Fell English | `clamp(13.5px, 1.4bu, 20px)`, line 1.28 |
| Labels and section heads (diamond bullet) | Fell English SC | `clamp(13px, 1.1bu, 17px)`, tracking .09em, `mid` |
| Running head | Fell English SC | same, tracking .14em, `mid`, centred |
| Chips (crew, stance, item, rite, custom) | Fell English / SC for names and stances | `clamp(13px, 1.35bu, 20px)` |
| Watch-job title / its cost line | SC / Fell English italic | `clamp(14px, 1.55bu, 22px)` / `clamp(13px, 1.1bu, 16px)` |
| Set out | Fell English SC | `clamp(17px, 2.25bu, 32px)`, tracking .1em |
| Tabs | Fell English SC | `clamp(13px, 1.3bu, 19px)`, tracking .07em |
| Folio (page number) | IM Fell DW Pica, old-style figures | `clamp(13px, 1.2bu, 18px)`, a short rule each side |
| Cue tags, name tags, captions | Fell English (italic) or SC | 13px fixed |

Italic carries secondary voice: epithets, status words, costs, empty-slot prompts. The opening
paragraph of a challenge gets a terracotta SC drop cap.

**Phone held sideways (844x390 is the test size):** nothing below 13px, short reading text
13.5px. The book's ratio widens from 1.6 to 2.1 when the viewport is landscape and at most
540px tall, and a compact layout applies when the book is at most 860px wide
(`@container book (max-width: 860px)`): busts instead of full figures on crew cards, rite and
customs on one row each, long road hints on hover or focus.

## The book

- **Two-page spread, always.** The book keeps its aspect ratio and fits the viewport:
  `width: min(100vw - 40px, (100svh - top - 26px) * ratio, 1320px)`. Umber cover with grain,
  two offset page beds under each page (stacked page edges), kraft pages with fibre and grain,
  each page's outer edge deckled, a soft gutter shadow at the fold.
- **Curtain swags** (mid and terracotta) hang at the outer top corner of every page: the
  proscenium.
- **Tabs on top**, tucked behind the pages at the top right: History (far), Challenge, Camp
  (ochre). The active tab is terracotta with sand text, raised and turned −1°. Crew pages belong
  to Camp; after Set out, Challenge opens the encounter step. Once the run has ended the road is
  over: History and *The End*.
- **Spreads:** Challenge (left: the challenge on its stage, what the crew know, Learn more;
  right: Stepping forward, three equal crew cards with one stance and one item each, Before the
  threshold, Customs, Set out), Encounter step (left: the step's beats, picture beside placard,
  alternating sides; right: the tableau on its stage, the consequence card, Gained/Lost, Read
  on), Camp (left: the camp vignette with the five crew in a line; right: lanterns, jobs, what
  is free tonight; the road across the foot of both pages), Crew (left: the member centre stage
  with name, epithet, status; right: Gift and Cost, Wound, Carries, Remembers), History (one
  entry per threshold with Gained and Lost, each with *Read it again*), The End (left: *The City*
  or *The Road Ends* on its cartouche, the end line, the crew as busts in camp-line order, each
  with one fixed line, Set out again; right: The Road So Far, one line per crossed threshold).
- **Stage wings crew switcher:** on a crew spread the other four members wait offstage, two per
  page, half hidden behind a tall terracotta curtain leg (with faint pleats) at the outer edge.
  Hover or focus brings one 2.2bu out, lights a pool under them and turns their name tag ochre;
  a click turns the page to them. The swags are tied up short on crew pages so the legs show.
- **Folios** count up across spreads (14–15 challenge, 22–23 camp, 24+ crew); history comes
  first, a re-reading keeps its History spread's folios, and the run end comes last.

### Page turn

The one animation in the game (episodes stay still).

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
- Forward (to a later tab, or a later crew member) turns the right page leftward; backward
  mirrors it. Pages are inert during the turn; a route that arrives mid-turn waits and runs after.
  Focus moves to the new spread's heading.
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
  (pools, moon). Never `border-radius` or a straight border on paper.
- **Placards.** Sand paper with fibre and grain, a deckled clip, a small drop shadow
  (`--sh`), turned −1.2° to 1.2°. `backed` adds an umber or terracotta sheet behind at a
  different angle. Spread titles sit on a pointed cartouche backed in umber. One idea per placard.
- **The clickable chip** (everything the player can change: crew slot, stance, item, rite,
  custom). A deckled paper chip, a brass pin at its top-left, a terracotta cut-paper chevron at
  its right. Hover lifts it 2px with a deeper shadow; focus draws a 2px dashed terracotta ring;
  hover and focus show a cue tag above it, an umber chip in 13px sand italic: *Choose who*,
  *Change stance*, *Exchange*, *Change rite*, *Change custom*. Empty slots read in mid italic
  (*Who else steps forward?*, *Add a custom*, `· · ·` for no stance); an empty crew slot shows a
  recessed three-layer arch niche.
- **Pickers.** A pasted sand placard popover, 15px, up to 23em wide, placed below, above or
  beside its anchor and kept on screen (re-placed on resize). Options show a 30px cut-out or a
  small diamond; the chosen one has a terracotta diamond; disabled ones fade to .45 and cannot be
  chosen. Arrows, Home, End and Tab move within it; Escape closes and returns focus. The watch
  picker ("Choose who") lists all five crew with their status: those already on watch are
  disabled, and the wounded can be picked only for Tend.
- **Confirming picker.** A step that cannot be undone asks first, in the same picker with a
  title and two options, the safe one first and focused: *Begin a new run* on History's newest
  spread opens *End this run?* with *Keep walking this road* and *End it and choose a new crew*.
- **Readings.** The picker's placard holding words to read and nothing to choose
  (`client/src/book/Reading.tsx`): 30em wide, its words at the book's short reading size, focus
  inside, scrolling within itself only when taller than the screen, and open while a threshold is
  told. Long reading never scrolls in a page; it opens from a chip with the cue *Read*: *What the
  crew know* (with an italic count line) on the Challenge spread, each *Gift*, *Wound* and the
  *Scars* by name and the item's description on a crew spread, *What the crew said* and *Turned
  face-up* on the told spread.
- **Watch-job action** (anything that spends a watch job: Learn more, each camp job). A double
  frame, umber outside and ochre inside, a dashed stitched border, terracotta lozenges in the
  corners, and the lantern cut-out hanging off its left edge. Title in SC, cost in italic:
  *spends a watch job · 1 left tonight*. **Whoever works the job** is pinned to its right end as
  a small bust in an arched cut-paper frame (umber rim, sand inside, the figure cropped to head
  and shoulders), held by a brass pin, named on a pale chip: *Selma* on the camp job, *Selma
  scouted* on Learn more. Both read the same watch state, so they always agree. With no jobs
  left it is `aria-disabled`: frame and lantern fade to .55 and the lantern greys, but the
  pinned bust stays full. On a compact book the bust hangs below the job's right end and the
  job's description wraps round it.
- **Set out.** The grandest button: a three-layer arch (umber, ochre, terracotta) with an ochre
  star at its head and two tassels, sand SC text, turned −1.5°, bottom right of the challenge's
  right page. Nothing else looks like it.
- **Plain actions** (Read on): a single ochre ticket, notched left and pointed right. Ordinary
  actions stay plain so the adorned ones keep their weight.
- **Consequence cards.** Kind is shown by paper, never by a grade word. Good: pale paper with a
  rounded sage rule inside and an olive sprig laid over its corner. Bad: torn umber paper, sand
  text. Grave: torn soot paper with a red wax seal. Under it, *Gained:* in sage or *Lost:* in
  terracotta, then the story's words. History entries repeat this with a sage diamond for gains
  and a terracotta cross for losses.
- **Crew state as shapes.** Stepping forward or hovered: a pool of light under the feet. Weary:
  seated, cropped low behind a cake of salt. Wounded: the figure's own sling and staff. On watch:
  an ochre name tag and a lantern beside the figure. Status words are lowercase italic: fresh,
  weary, wounded, on watch, spent.
- **The camp road.** A band across the foot of both pages at the same height, just above the
  folios: an SVG road with a hand-cut wobble (`#rough` filter), umber edge, far tan behind the
  camp and ochre ahead, a dotted track. Wells are dots (past: umber; ahead: sand ringed in umber),
  settlements a tent glyph, the camp a fire glyph with an ochre *You camp here* placard, the next
  threshold the arch ornament with its name, the fork two named placards with one-line hints,
  the city a silhouette with *its gates close at the new moon*.
- **The wait before the first beat.** Step 1's spread before its first beat, held still. Left:
  the challenge's name on its cartouche, its opening on a placard with the drop cap, the rite and
  customs committed as small ochre ribbons, and *The crew step up…* (after a retold telling, *The
  teller loses the thread, and begins again.* above it). Right: the challenge plate on its stage
  with the members sent forward standing as cut-outs at the stage's lip, each on a pale caption
  chip with name and stance. After a reload the loadout is gone, so the crew and ribbons are too.
- **Re-reading.** A crossed threshold's episode in the live step and told spreads, told whole at
  once, under the History tab with its History spread's folios; *Read on* as live, and *Back to
  History* in place of *The road goes on*. While it loads, one plain placard: *The pages are
  turning…*.
- **The run end's roll and road.** The roll: each crew member as a small bust in camp-line order
  beside one line, *<Name> walks in at the gates.*, *<Name> still walks.*, or in mid italic
  *<Name> stayed behind at <threshold>.* (never a death). The road: one clickable chip per
  crossing (pin, chevron, cue *Read it again*) with its ordinal in italic, its name in SC, and a
  sage diamond per gain and a terracotta cross per loss, nothing written out; eight fit a compact
  page.
- **Lanterns = jobs left.** Under "Tonight's watch · 2 slots", one lit lantern with a warm glow
  for each free slot, then one grey unlit lantern for each slot used, then *1 left tonight*. No
  names here: who does what shows on the jobs.
- **Missing art.** Until an item has its picture, draw a small cut-paper SVG glyph in the palette
  (the prototype has beads, a sealed letter, a lump of gum); an empty slot is a niche. Never a
  grey box or a broken image.

## Imagery

- Every picture is an **isolated cut-out on a transparent background**: irregular silhouette, no
  frame, no box, no background. The stage behind it (sky, dunes, floor, arch) is built in CSS
  paper layers, so pictures never sit in rectangles.
- The generator bakes a soft halo into the alpha; the `#cut` SVG filter
  (`feFuncA slope 3.5 intercept -2.3`) trims it to a crisp paper edge, and a drop shadow follows
  the silhouette. Apply both to every cut-out.
- Three or four paper depths, faint fibre, torn deckled edges, small soft shadows between
  layers, light from the upper left. Terracotta is the only accent; no outlines, no gloss, no
  gradients, no text, never pure black.
- A working salt caravan: plain labourers' clothes and headwraps, camels, wells, ropes, salt
  cakes. No palaces, onion domes, sultans, genies or magic lamps; spirits are only "the unseen".
- **Pictures carry mood, never clues.** A challenge plate shows only the challenge's fixed core,
  never a rolled part; a tableau shows what already happened.
- Each crew member is known by outline and props (Musa's sling and staff, Halima's camel, Nour's
  tablet and cord, Selma's rope and jar, Farida's striped cloth). Keep their props in every
  picture of them.

## Image generation

Generate only when the owner asks for art (each call is paid; `generate-image` holds the budget
rules). Every image so far used this **style block**, verbatim, first in the prompt:

> Layered paper theatre cut-paper illustration: three or four depths of tinted handmade paper
> (umber #3A281E nearest, mid-brown #7C5A3C, far #B08A5E, ochre #E2B57A, sand #EFDDBC,
> terracotta #B4532A as the only accent), faint paper fibre, torn deckled edges, small soft cast
> shadows between layers, light from the upper left; never pure black, no gradients, no gloss,
> no outlines, no text. A working salt caravan in a desert of wells: plain labourers' clothes and
> headwraps; no palaces, onion domes, sultans, genies or magic lamps. Isolated cut-out on a
> transparent background, irregular silhouette, no frame, no background, fully visible with
> clear margins, not cropped.

Then one subject sentence from the templates below, always with `-b transparent` and one `-i`
reference from `assets/paper/`. WebP references are fine: the script re-encodes them.

```
~/.claude/skills/generate-image/venv/Scripts/python ~/.claude/skills/generate-image/scripts/generate_image.py \
  "<style block> Subject: <subject>" <scratchpad>/<name>.png \
  -s <size> -b transparent -i D:/projects/narrative-rogue/.claude/skills/narrative-rogue-style/assets/paper/<reference>
```

| Subject type | Size | `-i` reference | Subject template |
|---|---|---|---|
| Crew figure | 1024x1536 | `crew-selma.webp` (or the crew member's own figure when redrawing them) | A full-length standing figure of `<name>`, `<age, build>`, `<role>` of the salt caravan, in `<plain clothes and headwrap>`, holding `<their props>`, `<a pose that shows their gift>`, standing on a small torn scrap of ground. |
| Item | 1024x1024 | `item-camel-bell.webp` | A single `<item>`: `<material, size, wear>`, shown whole and slightly turned, as if lifted off the page; no hands, no ground. |
| Challenge plate | 1536x1024 | `lender-of-shade.webp` | `<The challenge's fixed core: place, being, hazard or rite>` as one staged set piece with `<its always-true signs>`; low dune layers behind; no crew. |
| Scene vignette or tableau | 1536x1024 | `tableau-pouring.webp`, plus the crew figures who appear | `<Who>` `<doing what>` at `<place>`, each with their own props, on a ground strip with a few far dune layers, the whole scene an irregular torn-edged island. |
| Wide frieze | 3072x1024 | `frieze-caravan.webp` | `<A procession or landscape>` in a long low strip, figures small, torn top and bottom edges. |
| UI ornament or token | 1024x1024 (arch 1536x1024) | `ornament-arch.webp` or `token-watch.webp` | A `<ornament>` in layered cut-paper fretwork, symmetrical, front-on, umber, mid-brown and ochre with terracotta dots. |

After generating: look at it (no background, nothing cropped, no text, no pastiche), convert to
WebP at quality 90 with alpha kept (the `edit-image` skill converts formats), save it as
`client/public/art/<crew|items|traits|challenges|tableaux|ui>/<content id>.webp` (challenges by
their `picture.id`), and add it to `client/src/art.ts`. Copy it into `assets/paper/` only when it
should become a new reference.

## Tone of voice

Short lines, large type, one idea per placard. The words are the story's, taken from the content
files; the interface never invents game facts and never shows a grade.

| This | Not that |
|---|---|
| The tree drinks, and its shade spreads deep and cool. The crew rest out the noon. | Success! +1 Rest. |
| *Lost:* Musa came up with an echo in his ear. | Musa took 1 wound (Setback). |
| *spends a watch job · 1 left tonight* | Cost: 1 AP (1/2 remaining) |
| *Who else steps forward?* | Select unit |
| *Selma scouted* | Assigned: Selma |
| weary · if sent, arrives spent | Fatigue debuff active |
| Ask Leave Aloud · We pour the first water | Ritual 2 · Custom slot A |
| the unseen | djinn, demons, spirits of the sands |

- **Theatrical restraint:** a staged moment, lit from the side, held still; no melodrama.
- **Handmade:** things are cut, tied, poured, carried; labour you can feel, not slick UI talk.
- **Crew warmth:** weary crew sit down; we notice and say so plainly, without sentiment.
- No grade words anywhere a player looks (success, triumph, mixed, setback, catastrophe), and
  the book never narrates a death.

## Avoid

- Arabian Nights pastiche: palaces, onion domes, minarets, sultans, courts, scripture, genies,
  magic lamps, flying carpets, jewelled turbans.
- Imitating any known silhouette film, animator or illustrator.
- Pure black, anywhere.
- Boxes, frames or rectangles around pictures; pictures with backgrounds.
- Gradients or gloss on paper. Gradients are only for light and metal: the gutter shadow, the
  lantern glow, brass pins, the wax seal, the page-turn shading and cast shadows, the Set out
  tassels.
- Straight borders and rounded rectangles on paper; random shapes that change per load.
- Clickable things that look like plain text, or plain things that look adorned.
- Animation other than the page turn and small hover lifts.
- Text below 13px.

## Where things live

| What | Where |
|---|---|
| Approved prototype (the canonical design) | `.claude/skills/narrative-rogue-style/prototypes/wings.html` |
| CSS excerpts and page-turn code | `.claude/skills/narrative-rogue-style/references/book-css.md` |
| Style explorer (how the look was chosen) | `.claude/skills/narrative-rogue-style/style-explorer.html` |
| Generation references, WebP with alpha | `.claude/skills/narrative-rogue-style/assets/paper/` |
| Founding reference: the layered paper theatre image the owner chose the direction from (opaque, not a cut-out) | `.claude/skills/narrative-rogue-style/assets/layered-story.png` |
| Game art, served | `client/public/art/` |
| Art manifest, by content id | `client/src/art.ts` (`crewArt`, `itemArt`, `traitArt`, `challengeArt`, `tableauArt`, `uiArt`) |
| Colour and font tokens | `client/src/index.css` (`@theme`); fonts linked in `client/index.html` |
| The client's stylesheet, the prototype's CSS ported (ADR-0024) | `client/src/book/book.css` |
| Deckled edges, generated once before the first render | `client/src/book/deckle.ts` |
| Page turn: the component, and its numbers as pure functions | `client/src/book/PageTurn.tsx`, `client/src/book/turn.ts` |
| The wait, and the step and told spreads (live and re-read) | `client/src/episode/EpisodeSpreads.tsx` |
| Re-reading a crossed threshold; *Begin a new run* and its picker | `client/src/history/PastSpread.tsx`, `client/src/history/BeginAnew.tsx` |
| The run end spread | `client/src/end/EndSpread.tsx` |
| Product decisions behind the look | `concept/decisions.md` |

### Reference assets

| File | Subject | Game art |
|---|---|---|
| `crew-farida.webp`, `crew-halima.webp`, `crew-musa.webp`, `crew-nour.webp`, `crew-selma.webp` | Crew figures, 1024x1536 | `crew/<id>.webp` |
| `item-camel-bell.webp`, `item-lute.webp`, `item-palm-rope.webp`, `item-salt-cake.webp`, `item-tally-cord.webp`, `item-waterskin.webp` | Items, 1024x1024 | `items/copper-camel-bell`, `three-string-lute`, `palm-rope`, `cargo-salt-cake`, `tally-cord`, `well-water-gourd` |
| `item-whistle.webp` | Musa's work whistle, a trait emblem, 1024x1024 | `traits/musa-work-whistle.webp` |
| `lender-of-shade.webp` | Challenge plate, 1536x1024 | `challenges/challenge.lender-of-shade.main.webp` |
| `tableau-pouring.webp` | Episode tableau, 1536x1024 | `tableaux/lender-of-shade-asks-water-at-the-root.webp` |
| `camp-wild.webp` | Camp vignette, 1536x1024 | `ui/camp-wild.webp` |
| `frieze-caravan.webp` | Wide frieze, 3072x1024 | `ui/frieze-caravan.webp` |
| `ornament-arch.webp` | Stage arch ornament, 1536x1024 | `ui/arch.webp` |
| `token-watch.webp` | Hanging lantern, the watch token, 1024x1024 | `ui/lantern.webp` |
