---
plan-id: crew-spread-and-one-custom
title: One Crew spread, paper slips on Crew, Items and Rites & Customs, one custom per threshold, a clearer who-picker and a pictured Set out
status: approved
created: 2026-11-28
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: []
decisions:
  - id: ADR-0027
    title: The book turns a page per spread, not per hash; choosing a crew member redraws the Crew spread's right page in place
    status: proposed
    context: The crew overview and the five crew pages become one spread whose right page follows the member chosen on its left, while #crew-<id> stays addressable.
    decision: PageTurn's frame key becomes the spread's key (every crew route is '#crew'), and the frame's value carries the route, so a change of member re-renders without a leaf turn.
type: feature
complexity: complex
---

# One Crew spread, paper slips, one custom per threshold, a clearer who-picker, a pictured Set out

Confirmed by Odin Mühlenbein on 2026-11-28: every decision this plan states

Reviewed on 2026-11-28 by a simplicity reviewer, an architecture and conventions reviewer and one
cold correctness read; their findings are folded in (where the frame memo lives, a parsed-route
type for `#crew`, the exchange icon's busy contract, the view class, an empty Carries, placards on
gifts only, smaller doc and dead-code items).

## Problem

After the book redesign the crew are split over an overview spread and five member spreads, so
reading the crew means turning pages; the wide book's reference pages (a member's gifts and item,
Items, Rites & Customs) are plain text on the page and Items lists things the caravan does not
have. The loadout allows two customs, which the owner now wants to be one. The who-picker does
not show who is already on another card or who would arrive spent or wounded, the Challenge's
left page carries two lines that say nothing (*Free tonight: swap items ·*, *Tonight's watch · 2
slots*), and Set out is drawn as an arch rather than a picture of the caravan leaving.

## Approach

**The owner's decisions (Odin Mühlenbein, 2026-11-28, in session; recorded as his):**

1. **Crew is one spread.** Left: the camp picture with the walking crew lined up under it (status,
   lantern if on a job). Right: the selected member's details (what `#crew-<id>` shows today).
   Selecting a figure on the left changes the right page. Replaces the overview + member split.
2. **Crew details on a wide book:** each gift with its cost on its own paper slip; the carried item
   on one slip too, with a small *exchange* icon beside the item's picture that opens the existing
   Exchange picker. A narrower book keeps its chips (ADR-0026).
3. **Items** shows only what the caravan can use: items carried by walking members and spares,
   each on a paper slip saying who carries it.
4. **Rites & Customs** shows all (all are available each night), each on a paper slip, and marks
   the ones chosen for the coming threshold.
5. **One rite and one custom per threshold** (was one rite, up to two customs). A game rule.
6. **Who-picker:** members already on another card are subdued; small icons flag who is wounded
   and who works a job tonight (arrives spent). No new rule.
7. Remove *Free tonight: swap items ·*; keep *Ask what they remember*.
8. Remove *Tonight's watch · 2 slots*; the lanterns alone show the watch.
9. **Set out becomes a generated picture** of the caravan setting off (camels loaded, turned to the
   road), in the paper look; the picture is the button. Paid generation approved, cap $0.50.

**The agent's choices (claude-code, AI):**

- **One spread in place (ADR-0027).** Today every hash is its own PageTurn frame, so `#crew-a` to
  `#crew-b` would turn a leaf that lands on an identical left page. `route.ts` gains
  `spreadKey(route)` (every crew route gives `#crew`, every other route its hash), used as
  `frameKey`, and the frame's `value` becomes `{ book, route }`, memoised on the book and the
  route's hash (PageTurn re-sets its state whenever `value` changes identity, `PageTurn.tsx` 212,
  so an unmemoised object would loop). Because `App` returns early before `book` and the route
  exist (lines 77–100), the open book's part (lines 102–121) moves into a small
  `OpenBook({ book, route, lastStep, moves })` component in `App.tsx` with non-null props, so the
  memo, the frame key, `forward` and `render` sit together without breaking the rules of hooks.
  `render` and `forward` read `frame.value.route`; `routeOf` (lines 35–38, "every frame key is a
  route's hash", no longer true) is deleted. A turn's outgoing frame keeps its own route in its
  value, so it draws itself as it was. The page keys become `#crew:l`/`#crew:r`, so the left page
  stays mounted; `Spreads.tsx` keys `CrewRight` by id so a picker open for one member closes on
  the next. Alternatives: a leaf turn per member (rejected: it redraws an unchanged left page and
  fights the owner's "changes the right page"); the selection as component state without
  `#crew-<id>` (rejected: the owner wants it addressable). Focus stays on the chosen figure
  (`aria-current="true"`), since nothing turns.
- **Routes.** The `roster` route kind goes. `parseHash` gets its own return type,
  `Asked = Route | { kind: 'crew'; id: null }`, and `#crew` parses to the null-id form; `useRoute`'s
  `open` and `resolve` take `Asked`, and `resolve` returns a `Route` whose crew id is always a
  string, so `toHash`, `rank`, `tabOf` and `Spreads.tsx` never see a null. `resolve` opens the
  first walking member in camp-line order for a null id or a member not walking, and the URL is
  rewritten to `#crew-<id>` as for any resolved route. `rank` gives every crew route one place
  (`STEPS + 2`) and loses its `crew` parameter; `direction` stops computing the walking crew. The
  Crew tab still links `#crew`; it does not remember the last member viewed (nobody asked).
- **Files.** `RosterSpread.tsx` is folded into `CrewSpread.tsx` and deleted: the camp, the
  cartouche and the lineup become `CrewLeft`; the member centre stage and the stage wings
  (`Wings`, `onStage`) are deleted, with their CSS (`sw-*`, the crew pages' short swags,
  `rosterstage`, `.s-crew`). Both pages use `view="crew"`: the `.v-roster` rules for the title and
  the camp stage (`book.css` around 473–474) move under `.v-crew` for the left page, the
  member-page title and centre-stage rules (around 575–582) go, and the container queries keyed
  on `.v-crew` (around 786–789) are rechecked for the new pages. `CrewRight` gains a small header
  at its top (name in SC, old trade, status), the details that were on the left, and is split
  into `Marks` and `Carries` components in the same file, the seam the last review flagged
  (`2026-11-28_build-followup.md`, Suggested Follow-Up Work) and this task grows.
- **Slips are placards.** "Paper slip" is drawn with the existing `Placard` (sand, deckled, turned
  a little, small shadow), not the umber `.slip`, which stays the refusal's look. On Crew each
  gift with its cost gets one, as the owner asked; the wound and the scars stay written out as
  today (`mark-read`), which keeps the page inside its height without a size-specific fallback.
  Carries is one placard: item picture, the exchange icon beside it, name, description. A member
  who carries nothing gets the placard with *nothing* in mid italic where the name goes and the
  icon where the picture would be, since the picker still offers spares and swaps. The exchange
  icon is a small inline cut-paper SVG (two curved arrows, terracotta) in a button named
  `Exchange: <item or nothing>`, `aria-haspopup="dialog"`, opening the same picker the chip opens
  today. It is built on `Pick`'s button path (a variant without the chip body, or a shared inner
  button), so it keeps `Pick`'s contract: `aria-disabled` and opens nothing while `busy`; absent
  while reading or with no choices, as the chip's `onOpen` is null then.
- **Articles on slips.** `Article` (the two-way entry of Items and Rites & Customs) draws its whole
  form on a `Placard`; `ArticleWhole` itself stays plain, so readings and the Challenge's chosen
  rite and custom are unchanged. `Entry` gains `chosen?: boolean`: a chosen entry's placard is
  backed in terracotta and its chip carries the picker's terracotta diamond, its accessible name
  ending *, chosen*; its meta line reads *Chosen for <challenge name>*. Chosen comes from
  `data.form`: the loadout being chosen at the night (the mark follows the player's choice as they
  make it), the committed one during a telling, and nothing after a reload, as the wait shows
  nothing then.
- **Items filter.** `ItemsSpread` keeps the catalogue's order but only items with a walking carrier
  or a spare (`holdersOf`, the test written out in `ItemsSpread`), halved over the two pages as
  now. `holdingLine`'s *Not with the caravan* branch becomes unreachable and is deleted. With
  nothing at all, the left page says, in mid italic, *The caravan carries nothing.*
- **One custom: the form, not the wire.** `LoadoutForm.customs` (two slots) becomes
  `custom: string | null`; `setCustom(form, custom)` replaces the slot-index version; `customChoices`
  and `CustomChoice` are deleted (the custom picker is built like the rite's). `ChosenPrep` keeps
  its signature; its call site passes the one custom as a list. The request keeps
  `customs: string[]`, sending zero or one: the server model, stored history, the episode wait's
  ribbons and the evals all read a list, and a list capped at one by the server's check costs
  nothing. Server: `MAX_CUSTOMS = 1` with singular copy (*N customs are sworn; at most one may
  be*). No stored state needs migrating: an open run stores no pending loadout (`RunState` has no
  such field; the loadout lives only in the in-memory telling), and crossed thresholds' `set_out`
  with two customs still loads, since only a new Set out is checked. The arbiter prompt states no
  count; its plurals stay ("the customs", any number), so `PROMPT_VERSION` does not move. The one
  bake-off case with two customs (`empty-waystation-meal-refused`) keeps `no-strangers-salt`, the
  vow its `why` rests on; this changes the case-set hash, so an earlier eval run folder can no
  longer be resumed, acceptable as none is in flight. `harness/bot.py` keeps its own
  `MAX_CUSTOMS` (the bot sees only what a player sees).
- **Who-picker.** `slotChoices` returns, per member, `elsewhere` (on another card) and `flags`,
  replacing the misnamed `weary`. The flags come from a new `flagsOf(run, member)` in
  `book/names.ts` (`'job'` when on a job tonight, `'wounded'` when wounded), beside the other
  standing words there. On the server, weary means only having worked a job tonight
  (`run/state.py` 78, 141), so there are two icons, not three: the lantern cut-out for a job, a
  small cut-paper bandage SVG for a wound. `PickerOption` gains `subdued?: boolean` (faded to .55,
  still choosable) and `marks?: ReactNode` (icons beside the picture, `aria-hidden`; the sub line
  keeps saying it in words through `forwardStatus`). A member on another card stays **choosable,
  to move**: choosing them swaps the two cards, as `setSlot` already does; disabling them would
  make the player empty the other card first. Their sub line adds *on another card*.
- **Watch and free line.** `Watch` keeps only `Lanterns`; the lanterns' *N left tonight* text goes
  too (the lanterns keep their accessible name, and Learn more's cost already gives the count), the
  owner's "only visually". The free line keeps the *Ask what they remember* ticket, the clues and
  *Nothing is left to ask about.*
- **Set out as a picture.** The `SetOut` component itself changes, so both its uses (the
  Challenge and the crew pick's *Set out with these five*) keep one look and Set out stays unique
  (style kit). It draws the picture (`uiArt.setOut`, `client/public/art/ui/set-out.webp`) above a
  small SC caption holding its children; the button's accessible name is the caption; hover lifts
  it; disabled fades to .62 and does nothing, as now. The arch layers, star and tassels go, with
  their CSS. The refusal slip's `bottom` rules that reckon Set out's arch height (`book.css` around
  lines 308 and 310) read one new variable for the picture's height plus caption. Generation: the
  style kit's Scene vignette row (1536x1024, `-b transparent`, `-i frieze-caravan.webp`), subject
  *Two laden camels and three caravan walkers in headwraps setting off, seen from behind and turned
  toward a road that runs out of the picture to the right, loads roped with salt cakes, on a small
  torn scrap of ground; no sky.* At most three paid calls (cap $0.50 by the budget tool), looked
  at by eye at its shown size on all three screens.

## Changes

| File | Change |
|------|--------|
| `client/src/book/route.ts` | Drop `roster`; `Asked` type from `parseHash`, taken by `useRoute`/`resolve`; `resolve` picks the first walking member; `rank` one place for Crew, no `crew` param; new `spreadKey(route)`; header comments |
| `client/src/App.tsx` | New `OpenBook` component holding the memoised `{ book, route }`, `frameKey={spreadKey(...)}`, `forward`/`render` on `frame.value.route`; delete `routeOf` (ADR-0027) |
| `client/src/book/Spreads.tsx` | One `crew` case; `CrewRight` keyed by id; drop the Roster import |
| `client/src/crew/CrewSpread.tsx` | `CrewLeft` = cartouche, camp, lineup (links with `aria-current`), `view="crew"`; `CrewRight` = header + `Marks` (gift placards whole, chips compact) + `Carries` (placard with exchange icon whole, chips compact; empty-hand form) + Remembers; delete `Wings`, `onStage`, centre stage |
| `client/src/crew/RosterSpread.tsx` | Deleted |
| `client/src/book/Article.tsx` | `Article`'s whole form on a `Placard`; `Entry.chosen` (backing, diamond, label) |
| `client/src/items/ItemsSpread.tsx` | Only held items; the empty line |
| `client/src/items/holding.ts` | Delete the *Not with the caravan* branch |
| `client/src/rites/RitesSpread.tsx` | Entries carry `chosen` and the *Chosen for* meta from `data.form` |
| `client/src/challenge/loadout.ts` | `custom: string \| null`; `setCustom(form, custom)`; delete `customChoices`, `CustomChoice`; `slotChoices` returns `elsewhere` and `flags`; header comment's rule |
| `client/src/book/names.ts` | New `flagsOf(run, member)` |
| `client/src/challenge/ChallengeSpread.tsx` | One custom chip (label *Custom*), custom picker like the rite's; who-picker uses `subdued`, `marks`, *on another card*; header comment |
| `client/src/book/Picker.tsx` | `PickerOption.subdued`, `PickerOption.marks` |
| `client/src/book/controls.tsx` | `SetOut` draws the picture and caption; the exchange icon button on `Pick`'s button path, same busy contract |
| `client/src/camp/NightActions.tsx` | `Watch` = lanterns only; free line without *Free tonight: swap items ·*; header comment |
| `client/src/book/paper.tsx` | `Lanterns` without the *left tonight* text; small `FlagIcon` (lantern or bandage) |
| `client/src/art.ts`, `client/public/art/ui/set-out.webp` | The new picture |
| `client/src/book/book.css` | Crew left lineup under the camp (`.v-roster` rules moved to `.v-crew`), right header, gift and carries placards, exchange icon; article placards and chosen state; picker subdued and marks; Set out picture and caption, slip offsets; delete `sw-*`, `rosterstage`, `.s-crew`, member-page title rules, `cust-pair`, `.so-*`, `.tas`, the watch label and lanterns' text rules |
| `client/src/testing/fixtures.ts`, client tests | Follow the form's `custom` |
| `server/src/narrative_rogue/run/threshold.py` | Docstring, `MAX_CUSTOMS = 1`, singular refusal copy |
| `server/tests/test_run_threshold.py` | Rename to `test_more_than_one_custom_is_refused`, two customs |
| `server/tests/fixtures/cases/anchor.yaml` | `dune-pair-answers` to one custom (its shuffled twin follows; `test_evals_cases.py` 393-397 still holds) |
| `server/src/narrative_rogue/evals/data/cases/anchor.yaml` | `empty-waystation-meal-refused`: `customs: [no-strangers-salt]` |
| `server/src/narrative_rogue/evals/probes.py` | Line 158's error copy no longer speaks of two or more customs |
| `harness/bot.py`, `harness/tests/test_bot.py` | `MAX_CUSTOMS = 1`, docstring; bold sends one custom |
| `concept/decisions.md` | New dated entry (owner's, 2026-11-28): one rite and one custom per threshold, noting it narrows "Loadout simplified"; a "Book structure" addendum for the one Crew spread, slips, Items filter, Rites marks, Set out picture |
| `.claude/skills/narrative-rogue-style/SKILL.md` | Spreads (Crew one spread; Items held only; Rites & Customs marks), drop the stage wings switcher and "or a later crew member" in Page turn, Set out component, Lanterns, the who-picker's subdued and flags (beside line 185's watch picker), one custom (lines ~90, 114, 178, 332), the file table's `RosterSpread.tsx` (line ~372) |
| `.context/development.md` | Line 71 (`#crew` opens the first walking member; no overview), lines 83, 85 (one custom) |
| `.context/decisions/0027-<slug>.md`, `.context/decisions.md` | ADR-0027 promoted at implementation |

## Tests

- `route.test.ts`: `#crew` parses to a null id and resolves to the first walking member; a member
  not walking resolves the same; `spreadKey` gives `#crew` for every crew route and the hash for
  others; `rank`/`direction` cases updated for one Crew place; the roster round-trip removed.
- `loadout.test.ts`: `setCustom` sets and clears the one custom; `toSetOutRequest` sends `[]` or
  `[id]`; `slotChoices` reports `elsewhere` for a member on another card and `flags` for a job, a
  wound and both; the `customChoices` tests deleted.
- `holding.test.ts`: the deleted branch's test removed.
- `server/tests/test_run_threshold.py`: two customs refused, one accepted.
- `harness/tests/test_bot.py`: bold sends exactly one custom.
- No tests for the CSS, the copy removals, the picture or the placards: verified by eye at
  844x390, 1280x720 (a ~1037px book) and 1440x900, ARBITER=rehearsal on free ports, no
  `--reload`, never touching the owner's servers or `server/runs`.

## Out of Scope

- A memory of the last crew member viewed for the Crew tab.
- Placards on the wound and scars (the owner named gifts and the item).
- Rewording the arbiter prompt's customs plurals (no count stated; would move `PROMPT_VERSION`).
- The prototype `prototypes/wings.html` two-slot customs (a reference, not the product).
- Flags in the watch picker (the owner asked for the who-picker).
- The build follow-up's other open items (content descriptions of redone pictures, History label
  collisions, `book.css` split).
