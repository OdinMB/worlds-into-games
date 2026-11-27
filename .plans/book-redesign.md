---
plan-id: book-redesign
title: Book redesign - camp actions on the Challenge spread, Crew, Items and Rites & Customs tabs, the road on History, no folios or chrome heads
status: approved
created: 2026-11-28
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: [accessibility]
decisions:
  - id: ADR-0026
    title: An entry the book shows whole on a full book and as a Read chip on a compact one is rendered both ways and switched by the book's container query
    status: proposed
    context: The owner wants full text on desktop and picture-and-name chips that open a reading on a phone, and the compact layout is already pure CSS at 860px.
    decision: Render both forms, marked whole-only and compact-only, and let the existing @container book (max-width 860px) query hide one; no JS width detection.
type: feature
complexity: complex
---

# Book redesign: camp actions on the Challenge spread, Crew, Items and Rites & Customs tabs, the road on History, no folios or chrome heads

Confirmed by Odin Mühlenbein on 2026-11-28: every decision this plan states

Reviewed on 2026-11-28 by one cold correctness read; its findings are folded in (the art prompt
template, the two camp lines that move, the band beside History's foot tickets, `#end` during a
telling, the carrier join and `Article`'s props, Camp-era comments elsewhere). The simplicity and
architecture reviewers were not run. Decision 7 (folios and chrome heads) was added by the owner
after that review.

## Problem

The book splits one night across two spreads: the encounter and its Learn more on Challenge, and
every other night action on Camp, so the player turns pages back and forth before each Set out.
Reference text is hidden behind chips even on a desktop with room to spare (a member's gifts, the
item they carry), and the 16 items, 6 rites and 6 customs can only be read one at a time from a
picker that shows rite and custom names alone. Rites and customs also have no pictures. Page
numbers and fixed running heads take room and say nothing.

## Approach

**The owner's decisions (2026-11-28, in session; recorded as his, not the agent's):**

1. **Crew pages (`#crew-<id>`)** show every gift (name, gift text, cost) and the carried item's
   picture, name and full description on the page. On the compact (phone) layout, entries stay
   picture/name chips that open the full text as today. No page may scroll except a step's beats
   ("desktop full, phone taps").
2. **The camp actions move onto the Challenge spread's LEFT page**, under the encounter's opening,
   where Learn more already sits: the watch lanterns, Learn more (Scout), Tend, Ask what they
   remember, the clues, the night-over line and the carried lines. On desktop the RIGHT page's free
   space shows the full descriptions of the currently selected rite and customs. The run cycle
   order stays (camp actions, then loadout, then Set out; `concept/decisions.md` "Run cycle",
   Firm). **The Camp spread is removed; Challenge becomes the default landing spread.**
3. **The Camp tab becomes "Crew"**, opening a new crew overview spread: every walking member with
   their status (as the camp's crew line shows it now, a lantern when on a job), each linking to
   their crew page; the wild-camp picture lives here.
4. **New tabs for Items and for Rites & Customs**, each an overview with every entry shown with its
   picture and all its details: items all 16 with description and who holds it (or spare); rites 6
   and customs 6 with description. Desktop full text, phone picture+name with a tap to read.
5. **The road band moves to the History spread.**
6. **Generate the 12 missing pictures** for rites and customs (approved paid generation, roughly a
   dollar or two), wired into `art.ts`.
7. **Delete from the book, everywhere they appear:** the page numbers (folios) in every page's
   foot, keeping the foot's ticket and action slots working; the running heads *The Road So Far*,
   *The Salt Caravan* and *Who Goes Through*; and Camp's *The Night Watch* head and its *The Nth
   Well* title, neither carried onto the crew overview. Other heads stay (a threshold's name and
   *The first step* on step spreads, *After the threshold*, *The Crew* and the member's name on a
   crew page).

**What changes, and how (the agent's choices).**

- **Routes.** `camp` leaves the `Route` union. New kinds: `{ kind: 'roster' }` at `#crew` (the
  overview; `#crew-<id>` stays the member page), `{ kind: 'items' }` at `#items`, `{ kind: 'rites' }`
  at `#rites`. `Tab` becomes `'history' | 'challenge' | 'crew' | 'items' | 'rites' | 'end'`, so each
  tab's id is its hash, as today. `resolve`'s fallback (no hash, an unknown hash, a step or told
  page with no telling, and `#end` before the run has ended) is `telling ? lastStep : CHALLENGE`:
  Challenge at a night, and during a telling the reader's step, as `#challenge` already resolves
  then (today `#end` mid-telling opens Camp; it now opens the step, so the URL never passes
  through `#challenge` during a telling). A member not walking opens the overview. The overview,
  Items and Rites open during a telling too, as Camp and crew pages did. Book order (`rank`, and so
  turn direction): History, Challenge, the steps, told, the overview, the walking crew in
  camp-line order, Items, Rites & Customs, the run end. An old `#camp` link is now an unknown hash
  and lands on Challenge; no alias is kept.
- **Folios go (decision 7).** `route.ts`'s `folio()` has no other user, so it and its two tests
  are removed; `rank()` and `direction()` stay for the turn's direction (a re-reading's place
  after its History spread stays in `rank`'s `pastOffset`). The `folio` prop leaves `Page`,
  `PageArgs` (`book/spread.ts`), `EpisodePage` (`episode/EpisodeSpreads.tsx`), `PastPage`
  (`history/PastSpread.tsx`), `HistoryPage`, every spread component and `Spreads.tsx`'s `page`
  objects, and `CrewPickPage`'s literal `folio={2}`/`{3}`. `Page` draws `.foot` only when it has a
  `back` or `foot`, still in its three-column grid with the middle column now empty, so *Earlier*
  stays left and *Later*, *Read on*, Set out stay right. `.folio` CSS goes; `--folioh` is
  replaced where it positioned things (the slip, the band) by the page's bottom padding, and
  anything that leaned on the folio's `margin-top: auto` to reach the foot gets it from `.foot`.
- **Running heads go where they are one of decision 7's.** `Page`'s `head` becomes optional and
  `.rh` is drawn only when given. Removed in Challenge (both pages), History (both), the
  re-reading's loading page (`PastLeft`/`PastRight`), the run end (both: *The Salt Caravan*, *The
  Road So Far*) and the crew pick (*Who Goes Through*, *The Salt Caravan*). The new spreads get no
  running head: each names itself on its cartouche. Pages that lose their head gain its height;
  their tops are checked by eye (step 9). `campTitle` in `book/names.ts` becomes dead with Camp
  and is removed with its test lines; `campStatus` stays (the watch picker and the overview use it).
- **Tabs** on the road: *History*, *Challenge*, *Crew*, *Items*, *Rites & Customs* (plain words,
  as the existing tabs are; cartouches carry the book's voice, e.g. *What the Caravan Carries*,
  *Rites* / *Customs*). Five tabs must fit the compact book at 844x390: if they do not, the last
  tab's "& Customs" is a span the compact query hides.
- **One mechanism for "desktop full, phone taps" (ADR-0026).** Two utility classes in
  `book.css`, `whole-only` and `compact-only`, hidden on the wrong side of the existing
  `@container book (max-width: 860px)` query. A page renders both forms; `display: none` also
  removes the hidden one from the accessibility tree. Alternatives considered: a JS hook measuring
  the book's width (a second copy of the 860px threshold, a first render in the wrong form, and a
  new mechanism where the compact layout is CSS everywhere else); one markup restyled by CSS (a
  chip that opens a popover on a phone but is plain text on desktop changes its role and focus
  behaviour, which CSS cannot do). The cost is duplicated DOM for the entries concerned, which is
  small.
- **`book/Article.tsx`**, the one shared entry used by the Items and Rites & Customs spreads (28
  entries over two spreads, identical shape). Props: `picture: string | undefined` (art URL; the
  glyph when undefined, through `Pic`), `name: string`, `meta?: string` (the item's holder line),
  `words: string`, `toggle` (the page's `usePicker().toggle`, so each spread keeps one picker and
  renders its `picker` once), `rot?: number`. Whole: picture, SC name, italic meta line, the
  words. Compact: a `Pick` with cue *Read*, picture and name, whose reading holds picture, name,
  meta and words. The crew page does not use it: its compact form is the existing mark chips
  (which group scars), so it renders a whole-only block beside its existing compact-only chips.
- **Challenge left page** absorbs `CampRight`'s content: the watch label and lanterns, Learn more
  and Tend as `WatchAction`s through `giveJob`, the job descriptions, the free line (*Free tonight:
  swap items · Ask what they remember*, the swap now being the Exchange chips on the right page),
  the clue lines, *Nothing is left to ask about.* under the same condition as today, the carried
  lines and the night-over line. To fit 844x390 without scrolling: on compact the lanterns, the job
  descriptions and the clue lines are whole-only (Learn more's cost line already says how many jobs
  are left, and the clues are in *What the crew know*, whose count includes them); the stage gives
  way first. `carried()` and the job descriptions move with the code from `CampSpread.tsx`.
- **Challenge right page**, whole-only under the prep row: the chosen rite and each chosen custom
  with picture, name and description; nothing for an empty slot. The rite and custom picker
  options gain their picture, as item options have (small visible change, follows the new art).
- **Crew overview** (`crew/RosterSpread.tsx`): left, a cartouche *The Crew* with *a settlement* /
  *a wild camp* under it (no well's name, decision 7) over the moon and the wild-camp vignette;
  right, the crew line of `campfig` links moved from `CampLeft` (figure in its shape, status tag
  from `campStatus`, lantern when on a job), on a stage of its own. Lost members are not shown
  (the owner asked for walking members; History and the run end name who stayed behind).
- **Items** (`items/ItemsSpread.tsx`): the catalogue's 16 items in catalogue order, 8 a page, each an
  `Article` with its picture and a holder line from `items/holding.ts`: *Carried by Selma*,
  *Carried by Selma and Idir*, *Carried by Selma, Idir and Nour*; *Spare* / *2 spare*; a carrier
  line and a spare line joined with ` · `; or *Not with the caravan*.
- **Rites & Customs** (`rites/RitesSpread.tsx`): rites on the left page, customs on the right, each
  an `Article`.
- **Crew page right**: the gifts, wound and scars whole-only (each as `EntryReading` already draws
  it: kind, name, line, cost), the existing `.traits` chip row compact-only; the carried item keeps
  its Exchange chip (picture and name), with the full description whole-only beside it and the
  `.idesc` chip compact-only.
- **History**: the road band across both pages of every History spread while the run is open (an
  ended run's *You camp here* would be wrong; the run end holds the road there). History pages
  have foot controls Camp never had (*Earlier*, *Later*, *Begin a new run*), so the band sits above
  the whole foot row: in `.v-history` its bottom is the page's foot height (the tallest foot
  control), its `.band-space` reserves band plus foot, and both pages keep the same band height so
  the road stays one line across the gutter. The entry placard and *Read it again* stay above the
  band; `.h-pic` (the crossing's picture, and on an empty History the caravan frieze, which stays)
  is the flexible block that shrinks first. The `--bandh` rules move from `.v-camp` to
  `.v-history`.
- **Art**: `riteArt` and `customArt` in `art.ts`, by id; `pictureArt` resolves `rite.<id>` and
  `custom.<id>`. A small `Pic` in `paper.tsx` (art or the bundle glyph) serves items, rites and
  customs; `ItemPic` becomes a call to it. **Visible consequence:** an episode beat that names a
  rite or custom picture now shows it instead of falling back to the actor's portrait.
- **Deleted**: `camp/CampSpread.tsx`, the `CAMP` constant, `folio()`, `campTitle`, and the
  `.v-camp` and `.folio` CSS. `camp/night.ts`, `watchFlow.ts`, `watchPicker.tsx` and `JobLine.tsx`
  stay: they are the night's rules and the history's job line, now used by Challenge and History.
- **Docs**: `concept/decisions.md` gets a dated 2026-11-28 "Book structure" entry with decisions
  1-5 and 7 as the owner's, and the 2026-11-23 entry is struck through as superseded, in the
  file's own convention. The style kit's `SKILL.md` (routes line, Tabs, Spreads, Folios (removed:
  no page numbers), the typography table's running-head and folio rows if any, Readings, Watch-job
  action, The camp road, Lanterns, Where things live, the art manifest's names, and the generated
  art folder list `<crew|items|traits|challenges|tableaux|ui>` gaining `rites|customs`) and
  `.context/development.md`'s route list, its "long reading opens from a chip" line (now: on a
  compact book) and any mention of folios or the removed heads are updated, and `book.css`'s
  `.fit` comment and the comments naming the folio. Camp-era and folio comments also change in
  `book/spread.ts`, `api/useRun.ts` (around line 69), `book/Book.tsx` (header, `view` list, foot
  props), `book/RoadBand.tsx` and `book/road.ts`.

**Not an architectural decision (no stub):** the route and tab names, the overview's layout, which
blocks go whole-only to fit the phone, how the foot grid looks without its middle: details, judged
by eye and kept in the plan.

## Changes

| File | Change |
|------|--------|
| `client/src/book/route.ts` | `Route`, `Tab`, `parseHash`, `toHash`, `resolve`, `rank`, `tabOf` as Approach; `CAMP` replaced by exported `CHALLENGE` and `ROSTER`; `folio()` removed; doc comments rewritten |
| `client/src/book/route.test.ts` | Camp expectations become Challenge/step/overview; new routes in `ROUTES`; order and tab cases for the new kinds; the two folio tests removed |
| `client/src/App.tsx` | `goOn`, `begin` and `routeOf` use `CHALLENGE`; header comment |
| `client/src/book/Tabs.tsx` | five tabs on the road; header comment |
| `client/src/book/Book.tsx` | `Page`: no `folio` prop or number, `head` optional, `.foot` only with `back`/`foot`; comments |
| `client/src/book/spread.ts` | `PageArgs` loses `folio`; header comment |
| `client/src/book/Spreads.tsx` | `openSpread`: `roster`, `items`, `rites`; `end` (never resolved before the end) draws Challenge; no folio computed or passed; Camp import removed; header comment |
| `client/src/book/names.ts`, `client/src/book/names.test.ts` | `campTitle` and its test lines removed |
| `client/src/book/Article.tsx` | **new** |
| `client/src/book/paper.tsx` | new `Pic` (art or glyph); `ItemPic` uses it |
| `client/src/book/book.css` | `whole-only` / `compact-only`; `.article` styles; Challenge left's night block; roster stage (from `.campstage`/`.crewline`, without the vignette gap); band rules under `.v-history`, clear of the foot row; items and rites grids; crew whole marks and item description; `.folio`, `--folioh` and dead `.v-camp` rules removed, the slip and band repositioned; `.foot` grid without a middle; comments |
| `client/src/challenge/ChallengeSpread.tsx` | `ChallengeLeft`: the night's actions from `CampRight` (with `carried()`, the job lines and the free line), no head; `ChallengeRight`: whole-only chosen rite/customs, pictures in rite/custom picker options, no head; no folio; header comment |
| `client/src/crew/CrewSpread.tsx` | `CrewRight`: whole-only marks and item description, compact-only chips; no folio; header comment |
| `client/src/crew/RosterSpread.tsx` | **new** |
| `client/src/items/ItemsSpread.tsx` | **new** |
| `client/src/items/holding.ts` | **new** |
| `client/src/items/holding.test.ts` | **new** |
| `client/src/rites/RitesSpread.tsx` | **new** |
| `client/src/history/HistorySpread.tsx` | `HistoryPage`: `RoadBand` and its space while the run is open; no head, no folio |
| `client/src/history/PastSpread.tsx` | no head on the loading pages; no folio |
| `client/src/episode/EpisodeSpreads.tsx` | `EpisodePage` and every step, wait and told page lose `folio`; heads stay |
| `client/src/end/EndSpread.tsx` | no heads, no folio |
| `client/src/start/CrewPickPage.tsx` | no heads, no folio |
| `client/src/book/RoadBand.tsx`, `client/src/book/road.ts`, `client/src/api/useRun.ts` | comments only (History and the new spreads, not Camp; no folio) |
| `client/src/camp/CampSpread.tsx` | **deleted** |
| `client/src/art.ts` | `riteArt`, `customArt`; `pictureArt` resolves `rite.` and `custom.`; comments |
| `client/src/art.test.ts` | rite and custom pictures resolve; mood and vignette still do not |
| `client/public/art/rites/<id>.webp` (6), `client/public/art/customs/<id>.webp` (6) | **new** generated art |
| `concept/decisions.md` | new dated "Book structure" entry, the old one struck through |
| `.claude/skills/narrative-rogue-style/SKILL.md` | sections listed in Approach |
| `.context/development.md` | route list; the scrolling/reading line; folio or head mentions |
| `.context/decisions/0026-<slug>.md`, `.context/decisions.md` | ADR-0026 promoted at implementation |

New files:

- `book/Article.tsx` — *Responsibility:* draw one reference entry whole on a full book and as a
  *Read* chip opening the same content on a compact one. *Exports:* `Article`.
- `crew/RosterSpread.tsx` — *Responsibility:* the crew overview spread. *Exports:* `RosterLeft`,
  `RosterRight`.
- `items/ItemsSpread.tsx` — *Responsibility:* the Items spread. *Exports:* `ItemsLeft`,
  `ItemsRight`.
- `items/holding.ts` — *Responsibility:* who holds an item kind in a run, and its line.
  *Exports:* `holdersOf(run: RunView, item: string) -> { carriers: string[]; spares: number }`
  (carriers are walking members' ids, in crew order), `holdingLine(holders, named: Names) -> string`.
- `rites/RitesSpread.tsx` — *Responsibility:* the Rites & Customs spread. *Exports:* `RitesLeft`,
  `RitesRight`.

## Steps

1. **Art (paid, approved).** Load the `generate-image` skill and follow the style kit's "Image
   generation": the style block verbatim, `-b transparent`, 1024x1024, one `-i` reference. Each
   piece's `picture.description` (in `server/src/narrative_rogue/content/data/salt_caravan/rites.yaml`
   and `customs.yaml`) is the subject, used whole; several are scenes (seated crew under a sky,
   figures across dunes, linked hands), so the Item row's "no hands, no ground" does not apply.
   Subject sentence: "A small emblem for a caravan <rite | custom>: <picture.description>, drawn as
   one compact cut-out group, figures small and plain in labourers' clothes, any sky or dunes only
   as a torn scrap behind them; no frame." Reference: `item-camel-bell.webp` for an object-only
   description, `tableau-pouring.webp` for one with figures. PNGs go to the scratchpad; convert
   each to WebP with alpha into `client/public/art/rites/<id>.webp` and
   `client/public/art/customs/<id>.webp`, as the existing art was. Look at each; regenerate one
   only if it breaks the Imagery rules (text, a frame, pure black, a full background, a clue) or
   leaves out what its description shows. Stop and report if spend passes about $3.
2. **Art manifest and `Pic`**, with `art.test.ts` first.
3. **Routes**, with `route.test.ts` first (`folio` tests removed); then `App.tsx`, `Tabs.tsx`,
   `Spreads.tsx`.
4. **Folios and heads out**: `Page`, `PageArgs` and every page component, `campTitle`.
5. **`holding.ts`** with its test first; `Article`; the Items, Rites & Customs and overview spreads.
6. **Challenge spread** (left night block, right descriptions), then delete `CampSpread.tsx`.
7. **Crew page** whole/compact split; **History** band.
8. **CSS** throughout, then the docs, comments and `concept/decisions.md` entry; promote ADR-0026.
9. **Checks:** `npm run client:test`, `npm run client:lint`, `npm run client:typecheck`.
10. **By eye, 844x390 and 1440x900** (Playwright): Challenge at a night with jobs left, with the
    night over and with carried lines; a crew page of a member with a wound and two scars; the
    overview with someone on watch; Items and Rites & Customs; History with no crossing yet
    (frieze and band), with the longest entry, and on a page with *Earlier* and one with *Begin a
    new run* (the band clear of every foot ticket); a step spread with *Read on*; the run end and
    the crew pick without their heads; the refusal slip still above the foot. No page number
    anywhere and none of decision 7's heads; no text under 13px, nothing off its page, nothing
    overlapping, nothing scrolling but a step's beats; five tabs fit. If the crew page's whole
    marks do not fit at 1440x900, scars past the first stay one chip there too; if a History entry
    does not fit above the band at 844x390, the band shortens on compact before anything else
    gives. **The server for this check:** `ARBITER=rehearsal` (the live arbiter is the default now
    and refuses to start without a key; no key enters the session), started **without
    `--reload`**, and the client by `npm run client:dev`; note both PIDs and stop both process
    trees (`taskkill /T /F /PID <pid>`) at the end of the same step, then confirm port 8000 is
    free. Clear `.playwright-mcp/` after.
11. Commit to `main` with a pathspec; do not push.

## Tests

- `route.test.ts`: `resolve` opens Challenge for no hash, an unknown hash (`#camp` among them), a
  step or told page with no telling, and `#end` before the end, all at a night; during a telling
  the same asks, `#end` included, open the reader's step; a member not walking opens the
  overview; the overview, Items and Rites open at a night and during a telling, and the run end
  once ended; `#crew`, `#items`, `#rites` round-trip through `parseHash`/`toHash`, and `#camp`
  parses to null; `rank` orders History, Challenge, steps, told, overview, crew, Items, Rites, end,
  with a re-reading still just after its History spread; `tabOf` puts the overview and crew pages
  under `crew`, Items and Rites under their own tabs.
- `items/holding.test.ts`: `holdersOf` counts walking carriers in crew order and spares, and
  ignores a member who stayed behind; `holdingLine` for one carrier, two (*A and B*), three (*A, B
  and C*), one spare, two spares, a carrier and a spare (` · `), and none (*Not with the
  caravan*).
- `art.test.ts`: `rite.<id>` and `custom.<id>` resolve to their art; an unknown rite id, `mood.`
  and `vignette.` ids do not.
- No tests for the spreads' markup, tab labels, heads, copy or CSS (static content and wiring;
  checked by eye in step 10).

## Out of Scope

- Any server change: the catalogue already carries every piece's description and picture id
  (ADR-0021 allows them).
- The style kit's prototype `prototypes/wings.html` and `references/book-css.md`: the prototype
  stays the record of the approved original design; `SKILL.md` describes the book as it now is.
- Marking on the Rites & Customs spread which ones the current loadout chose, or choosing from it;
  choosing stays on the Challenge spread.
- Showing who stayed behind on the crew overview.
- Descriptions inside the rite and custom pickers on a phone (the Rites & Customs tab gives them).
- Art for moods, vignettes or traits beyond Musa's whistle.
- Any running head not named in decision 7.
