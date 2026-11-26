---
status: implemented
type: feature
complexity: complex
---

# First playable, milestone 3: the book

Archived on 2026-11-26.

Milestone 3 of `.plans/completed/2026-11-25_first-playable.md` ("Milestones", M3), on top of
milestone 2 (`.plans/completed/2026-11-26_first-playable-m2.md`). The look is the style kit's:
`.claude/skills/narrative-rogue-style/` (`SKILL.md`, `prototypes/wings.html` and
`references/book-css.md`; the prototype wins where they differ). The sketch's key choices stand:
the prototype's CSS ported as one global stylesheet over the Tailwind tokens, the deckled clip
paths generated once into custom properties, hash routes as in the prototype, and the page turn
as one component wrapping the spread with no animation library.

Approved by Odin on 2026-11-26 ("Approve and build"), with *Read on* turning the steps by hand
and every behaviour choice above as written.

Reviewed on 2026-11-26 by three reviewers (simplicity, architecture, a cold correctness read);
their findings are folded in: the page turn renders the old spread itself instead of cloning
DOM, the URL always names the open spread and the game's own moves are explicit navigations,
the episode flow covers steps without a consequence and untold or retold tellings, the loadout
form becomes three slots, the data and actions move out of `App`, and the glyphs shrink to the
one item glyph.

## Problem

The game plays end to end, but on plain pages: selects, checkboxes and lists in two columns. The
owner's decisions ("Book look: Paper Proscenium", "Page turning is animated", "Book structure")
make the book the interface, and the approved prototype exists only as a static HTML page with
canned content. Until the client wears it, nobody can judge the game as it is meant to feel, and
the phone held sideways (844x390) does not work at all.

## Approach

Port the prototype, not reinterpret it. Its CSS moves almost verbatim into one stylesheet; its
markup helpers become small React components; its router and page turn become a hash route and
one wrapping component; its picker becomes one popover component. Every word and number on a
page comes from the run view and the catalogue, never from the prototype's canned deck.

**What the player sees, spread by spread** (all inside the one book, tabs on top):

- **Challenge** (`#challenge`). Left: the challenge plate on its stage under the arch, its name
  on the cartouche, the opening with a drop cap, then "What the crew know": the signs, the
  threshold's conditions, rumours (marked *Rumour:*), clues heard (*Selma remembers:*) and parts
  turned face-up. *Learn more* is the watch-job action, with the scout pinned as *Selma scouted*.
  Right: three crew cards in slots (who, stance, item), the rite, two customs, Set out.
- **Camp** (`#camp`). Left: the camp vignette (the wild camp art at a settlement too, until a
  settlement has its own), the walking crew in a line with their status tags, each a link to
  their crew spread; those on a job carry a lantern and an ochre tag. Right: the lanterns, the
  two jobs (Scout, Tend) as watch-job actions with their workers pinned, the lines carried from
  the road (a job more or fewer, a good word that waives Tend's item), and "Free tonight":
  *ask what they remember* as a plain ticket, then the clue heard. The road band runs across the
  foot of both pages.
- **Crew** (`#crew-<id>`, reached from the camp line). Left: the member centre stage, name,
  old trade, status. Right: each trait (Gift, Cost), each wound and scar, *Carries* (the
  Exchange chip, which opens the exchange options for every walking member, forward or not:
  take a spare, swap with another walker, put it down), *Remembers* (their history). The other walking members wait in the stage
  wings, two per page; a click turns to them.
- **Encounter steps** (`#step-1` to `#step-3`). Left: the step's title and its beats, picture
  beside placard, alternating sides, each actor captioned. Right: the challenge plate (or the
  variant's tableau where art exists) on its stage, the consequence card by paper (good: pale with
  sage rule and sprig; bad: torn umber; grave: torn soot with a wax seal), *Gained:* or *Lost:*
  with the story's words, and *Read on*. A step with no consequence shows no card.
- **After the threshold** (`#told`). Left: the epilogue on a placard and the debrief lines.
  Right: what was turned face-up (the reveal's parts, the hook, the deciding lines) and the
  plain ticket *The road goes on*. An untold threshold shows its one line and *Set out again*.
- **History** (`#history`, `#history-<n>`). One crossed threshold per page, two per spread,
  with its Gained (sage diamond) and Lost (terracotta cross) lines, what was given up, who
  stayed behind, and the night's jobs and clues. `n` counts spreads back from the newest:
  `#history` is `#history-1`, the newest two crossings; *Earlier* opens `n + 1` (a backward
  turn), *Later* `n - 1`. Before any crossing, one placard: *No threshold crossed yet.*
- **Crew pick** and **run end** get the book's shell, placards, cards and buttons but no tabs
  (they sit outside the run's three tabs). The run end's own spread design stays milestone 4's.

**Watch jobs and pickers.** A watch job opens the prototype's *Choose who* picker: every walking
member with their status, those already on a job disabled, and the wounded disabled for Scout.
After *who*, Scout asks *which part* (skipped when one part is face-down); Tend asks *whose
wound*, one option per patient and wound (*Musa: Echo in the Ear*; skipped when there is one
such pair), and *paid with* (skipped when a good word waives it or only one kind of spare is
left). The last choice sends the job. Escape at any point closes the picker
and sends nothing. The night's existing rules (`camp/night.ts`) say what each picker offers, so
the pickers offer exactly what the server will take, as the forms do today.

**The loadout cards.** The three cards are slots, as the prototype shows. *Choose who* on a slot
lists every walking member (with *weary · if sent, arrives spent* for those who worked a job),
plus *No one* to empty the slot; picking a member who already stands in another slot swaps the
two, as the prototype does. *Change stance* lists the stances. The item chip opens *Exchange*:
*Carries it* or *Leaves it at camp* first, then the exchange options the night already allows
(a spare, another walker's item, putting it down). The rite picker has *No rite*; each custom
chip lists the customs not chosen in the other, and *No custom*. Set out stays disabled until
every filled slot has a stance, as today.

**Reading an episode.** The episode streams into the step spread as today.

- Set out, once the server takes it, turns the book to `#step-1`. Until the first step begins,
  step 1's left page shows the plain waiting line (*The crew step up…*); milestone 4 dresses
  that wait.
- The reader turns with *Read on*, which appears once that step has ended, with or without a
  consequence. The next step may still be filling when they reach it. The book never turns on
  its own.
- *Read on* on the last step turns to `#told` once the telling is told.
- If the telling ends untold, *Read on* on whatever step the reader is on turns to `#told`,
  which then shows the untold line and *Set out again*; on step 1 with nothing told, the untold
  line and *Set out again* show on that page directly.
- If the telling is retold, a reader on a step page is turned back to `#step-1`, which carries
  the line *The teller loses the thread, and begins again.*; a reader on History or Camp stays
  where they are.
- After a reload mid-telling the playback replays from its first event, so a step route whose
  step has not arrived yet shows the last step that has (step 1 while waiting).

**While a threshold is told** the History and Camp tabs open for reading, with nothing to change:
the night is over. The spreads receive a `reading` flag (the run's phase is `telling`): watch
jobs show as `aria-disabled`, *Ask* is left out, and chips draw as plain placards that open no
picker. The Challenge tab opens the step the reader last opened.

**Refusals and waiting on the server.** While an action is in flight every control on the
spread is `aria-disabled` and opens nothing. A refusal from the server shows as a small torn
umber slip pinned at the foot of the right page, in sand italic, with the server's words, until
the next action or turn, as the plain pages show them today.

**The road band** shows the road as the player may know it: one well per threshold, past ones
umber, the camp's fire with *You camp here*, the next threshold's arch with its name, and the
wells ahead in sand with a tent at each settlement, ending at *the city* (*its gates close at the
new moon*). Crossed thresholds are not named on the band (History names them); thresholds ahead
are never named (ADR-0021). The game has no fork yet, so the band has none.

**Missing art.** An item with no art draws one small cut-paper glyph in the palette (a tied
bundle) on its chip, its card and in the pickers; an empty slot is a niche. Today every item has
art, so the glyph is a guard for content added later, kept because the style kit's rule is
"never a grey box or a broken image". Rites and customs are words on chips, as in the
prototype, and need no picture; beats keep their present fallback to the actor's portrait, then
the plate.

### Decisions this plan takes

- **The stylesheet is ported, not rewritten in Tailwind utilities.** The prototype's CSS goes
  into `client/src/book/book.css`, imported once after Tailwind. Its `:root` colour variables
  are defined from the Tailwind theme tokens (`--umber: var(--color-umber)` and so on), with
  `sage` and `pale` added to `@theme`, so the palette lives in one place. Alternatives: Tailwind
  classes in each component (rejected: the deckled clips, container units and `::before` layers
  would be long arbitrary-value strings that drift from the prototype, which stays the source of
  truth); CSS modules per component (rejected: the prototype's selectors cross components, such
  as `.card .item .chip > .pp`, and the compact container query touches nearly every block at
  once). Tailwind keeps the tokens only: no page, crew pick and run end included, keeps
  Tailwind layout classes after this. Worth an ADR (ADR-0024).
- **The deckle generator is TypeScript, run once before the first render**, writing the same
  `--dk-*` properties on `:root` from the same seeds, so the shapes match the prototype exactly.
- **Routes are the URL hash; the run decides what a route may open, and the URL always names
  the open spread.** `book/route.ts` parses a hash into a route and resolves it against the run
  and the playback: a step or `#told` with no telling opens Camp at a night; a step beyond the
  steps told so far opens the last one there is (step 1 while waiting); `#told` before the
  telling is told opens the last step; a crew id not walking opens Camp; an unknown hash opens
  Camp at a night and the reader's step during a telling. When the resolved route differs from
  the hash, the hash is rewritten with `history.replaceState`, so the URL and the page never
  disagree. The game's own moves are explicit navigations: a telling beginning opens `#step-1`
  (the book never turns on its own after that), a retold telling goes back to `#step-1`, *The
  road goes on* and *Set out again* open `#camp` (today each new night opens on Camp; that
  stays). During a telling the Challenge tab links to the step the reader last opened, as the
  prototype's tab links to `#turn` once set out. The App keeps no tab state of its own any more.
  Alternative: keep the tab in React state and draw the hash from it (rejected: reload and back
  would lose the page, and the prototype's routes are the contract the style kit names).
- **The page turn is one component, `book/PageTurn.tsx`, which owns the spread on show.** It
  takes the route's key and `render(route)` (the two pages for a route), and keeps `shown` and
  `queued` in its own state. On a new key it does not copy DOM: it keeps the outgoing route's
  rendered element, and for the turn React itself renders the new pages underneath, the old
  page still on its side, and the leaf's eight strip faces, each a window on `render(old)` or
  `render(new)` marked `inert` and `aria-hidden` (as the prototype's clones are). The strips'
  animations start in a layout effect on their refs, with the Web Animations API; when the
  first strip's animation is settled (its end, or its length plus 150 ms) the old element and
  the leaf are dropped and `shown` moves on. A key that arrives mid-turn becomes `queued` and
  turns after, from what is then shown. Under reduced motion the new pages fade in over the old
  for 260 ms instead. Forward or backward is decided by rank, as in the prototype: History,
  Challenge, steps in order, told, Camp, crew in camp-line order. The turn's numbers (frames,
  shading, reach) live in `book/turn.ts` as pure functions. A change within one spread (a choice
  made, a beat arriving) re-renders in place, with no turn. Alternative: clone the old DOM as
  the prototype does (rejected: a function component sees the DOM only after React has already
  rewritten it, and clones inside a React subtree break the next render).
- **One picker component, positioned and keyed as the prototype's.** Its placement (below,
  above, beside, kept on screen, re-placed on resize) and its keyboard moves (arrows, Home, End,
  Tab wrap, Escape returns focus) are pure functions tested on their own.
- **The watch-job flow is a pure step function**, `camp/watchFlow.ts`: given the run, the job
  and the choices made so far, it returns the next picker's options or the finished request.
  The forms' choice-reconciling logic moves into it and `JobForms.tsx` is deleted. Why a member
  is not offered (already on a job, wounded for a Scout, no wound to tend) comes from one new
  rule in `night.ts`, `whyNot(run, member, kind)`, on which `workersFor` is then built, so the
  rule is never written twice.
- **The spreads take data and actions as two objects.** `api/useRun.ts` (a hook) takes over
  from `App` the loading, the telling's subscription, the act-and-refusal wrapper and the
  loadout form, and returns `BookData` (run, catalogue, playback, form, busy, problems) and
  `BookActions` (job, ask, exchange, set out, change loadout, go on, begin, begin again).
  `book/Spreads.tsx` takes `(route, data, actions)` and switches to the spread, which reads what
  it needs. `App` becomes the route, the game's navigations and the book.
- **The episode spreads take their threshold as data** (`{ challenge, steps, told }`), not from
  `run.next`, so milestone 4's re-reading of a past episode adds a source and a route, not a
  rewrite.
- **One small server addition: `RunView.settlements`**, the positions whose camp is a settlement
  (`run.night.is_settlement` over the road). The band needs it for the camps ahead, and the rule
  belongs to the server; the client does not copy it. Alternative: the client repeats "every
  third" (rejected: two copies of a rule the simulation tunes).
- **No component tests, as before.** The client's tests stay pure functions under vitest's node
  environment; the spreads are checked by eye in Chromium at 844x390 and 1440x900 through a
  Playwright script in the scratchpad, against the rehearsal arbiter.

### Debt named

`App.tsx` already holds loading, the telling's subscription, actions, the loadout form and the
page choice, and passes seven or eight props to each page. The data and actions move into
`api/useRun.ts`, the route into `book/route.ts`, the choice of spread into `book/Spreads.tsx`;
`App` keeps only the navigations the game makes.

## Changes

Paths are under `client/src/` unless they start with `server/`, `client/` or `.context/`.

### Server

| File | Change |
|------|--------|
| `server/src/narrative_rogue/api/views.py` | `RunView.settlements: tuple[int, ...]`, the positions `p` in the road for which `is_settlement(p)`; filled in `run_view`. |
| `server/tests/test_api_views.py` | One test: an 8-threshold run's view has `settlements == (3, 6)`. |

### The book

| File | Change |
|------|--------|
| `index.css` | `@import "./book/book.css";` directly after `@import "tailwindcss";` (imports must come before `@theme`); `@theme` gains `--color-sage: #6f6b3c` and `--color-pale: #f4e8cc`. `book.css`'s `:root` maps the prototype's names onto the theme: `--sky: var(--color-sand)`, `--terra: var(--color-terracotta)`, the rest by the same name. |
| `book/book.css` (new) | The prototype's stylesheet, ported: tokens (palette from the theme, grain and fibre), the book, pages, type, placards, stage set pieces, wings, chips, watch-job action and worker, Set out, plain ticket, glyphs, status shapes, every spread's block, the road, the picker, the page turn, the compact container query, the stage-wings switcher and reduced motion. Selectors and values as the prototype's. |
| | *Responsibility:* the book's whole look. |
| `book/deckle.ts` (new) | The prototype's generators (`rect`, `band`, `arch`, `curtain`, `ridge`, `blob`) with its seeds, and `installDeckles(root)`, called once in `main.tsx`. |
| | *Responsibility:* the fixed paper outlines. *Exports:* `deckles`, `installDeckles`. |
| `book/turn.ts` (new) | `TURN`, `turnFrames()`, `dark(angle)`, `lite(angle)`, `settled(animation, ms)` (the prototype's `done`, the timer race), and the two cast shadows' keyframes the prototype computes inline (`wings.html` "Router and page turn": `reach` and the from/to opacities), named `reach(frame, sign)` and `castOpacity(frame, side)`. |
| | *Responsibility:* the page turn's motion and shading, as numbers. *Exports:* those seven. |
| `book/PageTurn.tsx` (new) | `PageTurn({ routeKey, direction, render })`: owns the spread on show; on a new key renders the old element, the new pages and the leaf's strip faces, runs the leaf (or the crossfade under reduced motion), queues a key that arrives mid-turn, and moves focus to the new spread's heading when focus was in the pages. |
| | *Responsibility:* turning from one spread to the next. *Exports:* `PageTurn`. |
| `book/route.ts` (new) | `Route` (`challenge`, `camp`, `history` with a page, `crew` with an id, `step` with a number, `told`), `parseHash`, `toHash`, `resolve(route, run, playback, lastStep)` (what a route may open, above), `rank(route, crew)`, `tabOf(route)`, `folio(route, run)`: each spread's place in the book order (history spreads oldest first, Challenge, steps 1–3, told, Camp, the walking crew in camp-line order) gives its left page `2k + 2` and its right `2k + 3`, so the numbers count up across spreads as the kit's do, without its fixed examples. Also `useRoute()`, the hook over `hashchange` returning `{ route, navigate }`, which rewrites the hash when `resolve` changed it. |
| | *Responsibility:* which spread is open, and where it sits in the book. *Exports:* those, and `useRoute`. |
| `api/useRun.ts` (new) | The hook that loads the catalogue and the open run, follows a telling, wraps each action with busy and refusals, and keeps the loadout form per threshold; returns `{ data: BookData, actions: BookActions }` and a `failure`. Moved from `App.tsx`, behaviour unchanged. |
| | *Responsibility:* the run as the client holds it, and what the player can do to it. *Exports:* `useRun`, `BookData`, `BookActions`. |
| `book/Book.tsx` (new, replaces `Spread.tsx`) | The book's shell: cover, page beds, gutter, the SVG `#cut` and `#rough` filters, the tabs slot, and the two pages inside `PageTurn`. `Page` (side, extra classes, wings, running head, folio) is exported for the spreads. |
| | *Exports:* `Book`, `Page`. |
| `book/Tabs.tsx` | Becomes the bookmark tabs: links to `#history`, `#challenge`, `#camp`; the open one terracotta and raised, `aria-current="page"`. Hidden on crew pick and run end. |
| `book/paper.tsx` (new) | The paper pieces with no behaviour: `Placard` (rotation, variant, backed), `Cartouche`, `Stage` (sky, dunes, floor, arch, lip, with a cut-out), `Cut` (a cut-out image), `FigBox` (a crew figure with its status shape: pool, weary bundle), `ConsequenceCard`, `Lanterns`, `Glyph`. |
| | *Responsibility:* drawing paper. *Exports:* those eight. |
| `book/controls.tsx` (new) | The clickable pieces: `Pick` (the pinned chip with cue tag), `WatchAction` (frame, lantern, pinned workers, `aria-disabled` with no job left), `SetOut`, `Ticket` (the plain button). |
| | *Responsibility:* what the player presses, each looking its part. *Exports:* those four. |
| `book/Picker.tsx` (new) | The popover: title, options with picture or diamond, chosen and disabled marks; opens on an anchor, focuses the chosen option, closes on Escape or a click outside and returns focus to the anchor. |
| | *Exports:* `Picker`, `PickerOption`. |
| `book/picker.ts` (new) | `placePicker(anchor, size, viewport)` and `nextFocus(index, count, key, shift)`. |
| | *Exports:* those two. |
| `book/road.ts` (new) | `roadStops(run)`: one stop per threshold (past, here, next, ahead), the camp before each, settlements from `run.settlements`, each with its x on the spread; and the city at the end. |
| | *Exports:* `roadStops`, `RoadStop`. |
| `book/RoadBand.tsx` (new) | The band across both pages from `roadStops`, as the prototype draws it (no fork). |
| `book/Spreads.tsx` (new) | `Spreads(route, data, actions)`: the one switch from a resolved route to its spread's two pages. |
| `api/types.ts` | `RunView.settlements: number[]`. |
| `App.tsx` | `useRun` and `useRoute`; the game's navigations (Set out taken → `#step-1`; retold while on a step → `#step-1`; the road goes on, set out again, a run begun → `#camp`); keeps the step the reader last opened; renders `Book` around `Spreads`, or the crew pick and run end, which ignore the hash. The `tab` and loadout state go to `useRun` and the hash. |

### The spreads

| File | Change |
|------|--------|
| `challenge/ChallengeSpread.tsx` (new, replaces `ChallengePage.tsx` and `LoadoutPage.tsx`) | The Challenge spread as above. |
| `challenge/loadout.ts` | The form becomes slots: `forward: (ForwardSlot \| null)[]` of length 3 and `customs: (string \| null)[]` of length 2, holes allowed. `setSlot(form, crew, index, member \| null)` fills, empties or swaps a slot (replacing `stepForward`, `stepBack`, `canStepForward`); `setCustom(form, index, custom \| null)` swaps with the other slot when the custom is already there (replacing `toggleCustom`); `setStance`, `canCarry`, `toggleCarry`, `reconcile`, `canSetOut` and `toSetOutRequest` skip the holes, and the request sends filled slots in slot order. New `slotChoices(run, form, index)`, `itemChoices(run, form, member)` (carry, leave, then the exchange options), `customChoices(form, index)`. The existing tests move to the slot form. |
| `camp/night.ts` | New `whyNot(run, member, kind)`: why a member may not work a job of this kind tonight (`on a job`, `wounded`, `nothing to tend`, `night over`), or null; `workersFor` is rebuilt on it. |
| `camp/watchFlow.ts` (new) | `watchStep(run, kind, chosen)`: returns `{ picker: { title, options } }` for the next choice (who, part, patient's wound, payment) or `{ request }`. Built on `night.ts`'s rules; a choice no longer offered counts as not made. |
| | *Exports:* `watchStep`, `WatchChoice`. |
| `camp/CampSpread.tsx` (new, replaces `CampPage.tsx`) | The Camp spread as above, with the road band. |
| `camp/JobForms.tsx`, `camp/ExchangeControl.tsx` | Deleted; `NIGHT_OVER` moves to `camp/night.ts`, which both the Camp and Challenge spreads read. |
| `camp/JobLine.tsx` | Kept for History's lines. |
| `crew/CrewSpread.tsx` (new) | The crew spread and the stage-wings switcher. |
| `episode/reading.ts` (new) | `readOn(playback, step)`: the route *Read on* turns to, or none yet (the next step once this one has ended; `#told` from the last step once told, and from any step once untold). |
| | *Exports:* `readOn`. |
| `episode/EpisodeSpreads.tsx` (new, replaces `EpisodePages.tsx`) | `StepSpread` and `ToldSpread` as above, each taking `{ challenge, steps, told }` (and the step number), not `run.next`. |
| `history/pages.ts` (new) | `historyPages(history)`: one entry per page, two per spread, newest first. |
| `history/HistorySpread.tsx` (new, replaces `HistoryList.tsx`) | One entry per page, newest first, *Earlier* to the next two. Run end keeps a compact list built from the same entry component. |
| `start/CrewPickPage.tsx`, `end/RunEndPage.tsx` | Dressed in the book's shell, placards, cards and tickets, with the book's classes in place of Tailwind's; behaviour unchanged. |

### Docs

| File | Change |
|------|--------|
| `.context/decisions/0024-book-css-ported-from-the-prototype.md` (new) | ADR-0024: the book's look is the prototype's stylesheet, ported whole as global CSS over the Tailwind tokens; components carry its class names; Tailwind stays for tokens and the start and end pages' small layout. Plus its line at the bottom of `.context/decisions.md`. |
| `.claude/skills/narrative-rogue-style/SKILL.md` | "Where things live": the client's stylesheet `client/src/book/book.css`, the deckles `book/deckle.ts`, the page turn `book/PageTurn.tsx` and `book/turn.ts`; the palette note on `sage` and `pale` says they are now in `@theme`. |
| `.context/development.md` | "Playing locally": the book's routes, and how to check it at 844x390 (Chromium's device toolbar, landscape). |

## Tests

Pure functions under vitest, as the client's tests are today.

- `book/deckle.test.ts`: `deckles()` returns the same polygons on every call, with every name
  the prototype writes; `page-l` (a `rect`), `cart` (a `band`) and `niche` (an `arch`) equal
  the prototype's strings, copied once from its output in a browser.
- `book/turn.test.ts`: frames run from 0° to 180° for the spine strip, with 37 samples; the
  bend is zero at both ends; `dark` is 0 at 0° and 0.5 at 90° and above; `lite` peaks at 38°;
  `settled` resolves on the animation's end or after its length plus 150 ms, whichever is first
  (fake timers); `reach` is the whole page at the start and none once the leaf stands upright;
  the landing page's cast shadow stays clear until the leaf passes 70°.
- `book/route.test.ts`: parse and format round-trip for every route; `resolve` opens Camp for a
  step or `#told` with no telling, the last step there is for a step beyond those told (step 1
  while waiting, and after a retold telling emptied them), the last step for `#told` before the
  telling is told, Camp for a lost or unknown member, Camp for an unknown hash at a night and the
  reader's step during a telling; `rank` orders History < Challenge < steps < told < Camp < crew
  by camp-line order, with older history spreads before newer; `folio` counts history pages
  first; `#history-<n>` past the oldest spread opens the oldest.
- `history/pages.test.ts`: two entries per spread, newest first; an odd count leaves the last
  right page empty.
- `camp/night.test.ts`: `whyNot` gives each reason, and null for a member who may work.
- `book/picker.test.ts`: placement below when there is room, above when not, beside when neither,
  always inside the viewport; `nextFocus` wraps on arrows and Tab, Shift+Tab goes back, Home and
  End jump.
- `book/road.test.ts`: past, here, next and ahead stops for a run at position 0, 4 and the last;
  settlements from the view; no stop names a threshold ahead of the next.
- `camp/watchFlow.test.ts`: Scout asks who, then which part, and skips the part when one is
  face-down; the wounded are offered but disabled for Scout; workers already on a job are
  disabled; Tend asks who, whose wound (skipped with one), paid with (skipped under a waiver or
  with one kind of spare) and returns the request; a wounded worker is offered only their own
  wound; a choice no longer offered sends the flow back to that choice.
- `challenge/loadout.test.ts` (moved to the slot form): `setSlot` fills an empty slot, empties
  one, swaps two members, and refuses a lost member; `setCustom` sets, clears and swaps;
  `toSetOutRequest` skips holes and keeps slot order; `itemChoices` puts carry or leave first, refuses carrying an item
  another forward member carries, then lists the exchange options; `customChoices` leaves out the
  other slot's custom.
- `episode/reading.test.ts`: no *Read on* before the step has ended; the next step once it has,
  with or without a consequence; `#told` from the last step only once told; `#told` from any
  step once untold.
- Server: the `settlements` test above.

No tests for the stylesheet, the components' markup, the glyphs' drawings or the copy.

## Checks by eye

With the rehearsal arbiter, a Playwright script in the scratchpad walks one run: crew pick,
Camp with a Scout and a Tend through the pickers by keyboard, Ask, a crew spread and its wings,
Challenge with three slots filled, Set out, the three steps and the told spread, History, and
the run end. Screenshots at 844x390 (landscape phone) and 1440x900, compared with the prototype
side by side; a check that no text renders below 13px; a check that nothing on any spread
overflows its page. Turns checked once with reduced motion on. Screenshots go to the project's
shared folder for the owner, not into the repository.

## Out of Scope

- Milestone 4: the run end's own spread, re-reading past episodes from History, the page that
  covers the wait before the first beat, a new run over an open one.
- New art. Missing pictures get glyphs; no image generation.
- A fork in the road, and holy places: the game has neither yet.
- Sound, and any animation but the page turn and the hover lifts.
- Any change to the night's or the loadout's rules; the server stays the authority.
