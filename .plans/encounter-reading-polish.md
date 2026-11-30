---
plan-id: encounter-reading-polish
title: Encounter reading polish - Go on without remembered taps, a reading-pace setting for Tell it all, overflow beats above the stage, a wait passage, item and Set out tips, the fold shadow
status: approved
created: 2026-11-30
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: [accessibility]
decisions:
  - id: ADR-0044
    title: A step's right page stacks its overflow beats above the stage, and the step's ending in a fixed room right under it
    status: proposed
    context: The owner asked on 2026-11-30 that beats continuing onto the right page come first, then the encounter image, with the step's result always attached below the image; ADR-0042 packed the right page's beats under the stage with the ending under them.
    decision: The right page draws the ribbons, then its beats column (top-anchored, measured as before, its whole height now its room), then the stage at a fixed height, then a fixed-height room for the ending directly under the stage, on every leaf whether or not beats reach that page; this narrows ADR-0042's slot order and ending placement, its packing rule otherwise unchanged.
type: feature
complexity: complex
---

# Encounter reading polish

Confirmed by Odin Mühlenbein on 2026-11-30: every decision this plan states (he chose the recommended option on the wait passage on the left page under the opening, turns still needing a tap under "All at once", and a disabled "The teller goes on…" while loading).

The owner's request, 2026-11-30, verbatim:
"crew selection: show item details on hover (reusabler component with loadout?)
disabled set out button: hover/tap tooltip on why it's disabled
Waiting screen before encounter: a bit more optional flavor to read (generate for each encounter), with encounter image centered on the right.
Add a tap/click symbol on the "Go on" button and highlight it a bit more. Disable when encounter results are loading. animate a little when player hasn't continued for a while even when the next step is ready.
Delete the "Tell it all" button. Turn this behavior into a setting isntead.
when encounter beats go on to the right page: beats first, then encounter image and result below. Beat result should always be connected to the encounter image.
page flip animation has a shadow at the fold added abruptly at the end"

## Problem

Seven small frictions in the episode and its surroundings: *Go on* looks like any ticket, stays
pressable while the stream has nothing to show (the tap is remembered), and never draws the eye;
*Tell it all* is a per-step button for what is really a reader's preference; overflow beats land
under the encounter image, splitting the image from its step's result; the wait before the first
beat (about 9-15 s) has nothing new to read; an item on the crew pick shows no details; a disabled
Set out never says why; and the page turn's fold shadow pops in as the leaf lands.

## Owner decisions to confirm (agent's recommendations)

Each line is a behaviour the owner may change; the plan is written to the recommendation.

1. **No more remembered taps.** While the next part of the step has not arrived, the foot's ticket
   is disabled and reads *The teller goes on…* (italic, no tap glyph), and a tap, click, Space or
   Enter does nothing; once the part arrives the ticket becomes *Go on* and the reader taps. This
   supersedes "a tap ahead of the story is remembered once" ("Beats by tap"). The rule "a page
   never opens empty" stays: the telling's first beat after the wait, and the first beat of each
   newly opened step or leaf, still appear on their own. *Alternative:* a greyed *Go on* with its
   glyph (a disabled control that invites a tap).
2. **The tap glyph and the highlight** go on both continue controls of a step, *Go on* and its
   *Read on* (a tap anywhere does either): a small cut-paper tapping hand in terracotta at the
   ticket's left, and the ticket at the larger size the summary's *The road goes on* uses. Every
   state of the step's foot (Go on, the teller's line, Read on, the empty hold) takes that larger
   height, so the right page's measured room never changes with the cue. *Alternative:* *Go on*
   only.
3. **The nudge.** Once *Go on* or *Read on* has been ready for 6 seconds without the reader going
   on, the ticket gives a small lift-and-settle (about 3 px, half a second) every 3 seconds until
   they do; each reveal restarts the count. Never on a disabled ticket or a page copy on the
   turning leaf; none at all under reduced motion (the larger ticket and glyph stay). This is the
   game's second animation, after the page turn, on the owner's word. *Alternative:* a slower
   delay (10 s), or a one-off nudge instead of a repeating one.
4. **Tell it all becomes a setting:** on the Settings spread's right page, *Reading* with a chip
   whose picker offers *One beat at a time* (the default, as now) and *All at once*. All at once
   means each step's beats, and then its consequence, appear the moment they arrive and are placed,
   on the spread open; a long step's next spread and the next step still turn only on *Go on* /
   *Read on* / a tap, so nothing turns under the reader. The packing and leaves are unchanged.
   Stored in this browser only (per device, not on the server or the run). Switching to all at
   once applies at once to the telling on show; switching back applies from the next threshold
   (what is shown stays shown). *Alternatives:* turning leaves by themselves (the page would move
   under someone reading); keeping it per run on the server (a preference is not game state, and
   it would cost a server change).
5. **Overflow beats above the image** (ADR-0044): on a step's right page, the beats that continue
   there come first under the ribbons, then the encounter image, then the step's consequence right
   under the image, touching it as today. The image and the consequence's room keep the same place
   on every step spread, whether or not a beat reaches that page, so nothing shown ever moves; a
   spread with no beat on its right page has open paper above the image. *Alternative:* the image
   at the top until a beat lands on that page (the image would jump down mid-step).
6. **The wait passage:** each challenge gets one short passage (2-4 sentences) for the wait, in
   the game's voice, written now by the agent and marked DRAFT in the content for the owner's read.
   It sits on the wait's left page under the opening and the sent ribbons, written out on a book
   wider than 860px and behind a *Read* chip on a compact one (a phone's left page has no room).
   The right page centres the encounter image on its page, the members sent forward at its lip.
   It tells only what the challenge's spread already shows (its opening, signs, stakes) and never
   reaches the arbiter. *Alternative:* the passage on the right page under the image.
7. **Item details on the crew pick:** the item line under each picked member's tag shows the same
   tip the loadout's item chip shows (its name and description) on hover and keyboard focus, and a
   tap opens the same words in a reading. The ten on the left page are unchanged. *Alternative:*
   also a tip on each of the ten.
8. **Why Set out is disabled:** both Set out buttons (the Challenge spread's and the crew pick's
   *Set out with these five*) show a tip on hover, keyboard focus or a tap while disabled: *Choose
   who steps forward*, *Choose a stance for Halima and Idris*, *Halima stayed behind* (whichever
   holds, in that order), *Wait until this threshold is told*, or *Pick three more*. No tip while
   the server is answering (that lasts a moment).

The fold shadow (request 7) is a bug with no behaviour to choose: the shadow is there throughout
the turn.

## Approach

Seven changes, one commit each, cheapest first: the fold shadow, the Set out tips, the crew pick
tip, the wait passage (server then client), the reader's cues and the pace setting, the right page
order. Then the documents.

### 1. The fold shadow (bugfix)

The gutter (`.gutter` in `book/book.css`, z-index 3, 46%-54% of the book) shades the fold under
transparent pages. The turning leaf's faces each carry their own paper (`.lpaper` in
`PageTurn.tsx`'s `Face`), which covers the gutter's half on the page the leaf lies over: at lift-off
the shadow vanishes under the leaf, and when the leaf is dropped on landing the half it covered
reappears at once. Fix: the leaf's paper carries the gutter's shading at its spine edge
(`.lpaper.l` at its right edge, `.lpaper.r` at its left), the same gradient halves as `.gutter`,
taken from one custom property so the two cannot drift. The shading then turns with the strip and
is exactly the gutter's when the leaf lies flat, at both ends of the turn. Strip faces' `.dark` and
`.lite` overlays sit above it, so the mid-turn shading is unchanged. No TS change. *Alternative:*
fading the gutter in with `castOpacity`'s `to` curve (a second animated layer to keep in step).

### 2. Why Set out is disabled

`canSetOut` in `challenge/loadout.ts` becomes the derived form of a new
`setOutBlock(form, crew)`: `{ kind: 'no-one' } | { kind: 'no-stance'; members } | { kind:
'stayed-behind'; members } | null`, members in slot order; `canSetOut` returns `setOutBlock(...)
=== null`, so the rule lives once and gains words, not a second copy. The server's refusals cannot
be reused: an empty forward row and a missing stance are refused by the request schema, and
`run/threshold.py`'s words name ids for a developer. `ChallengeRight` turns the block (and `still`,
a threshold being told) into the words in decision 8; `CrewPickPage` says how many more to pick
from `picked.length`. `SetOut` in `book/controls.tsx` gains `why?: string | null`: while disabled
with a reason, it renders a `.tip` (the existing tip look) described by `aria-describedby`, shown on
`:hover` and `:focus-visible` in CSS, and on a press (the button is `aria-disabled`, so the press
arrives) by a `told` state cleared on blur or after 4 s.

### 3. Item details on the crew pick (one shared tip)

The loadout's item tip is `<TipWords name={item.name} words={item.description} />` inside its
`Pick`. A new `ItemTip({ item })` in `book/controls.tsx` is that tip, used by `LoadoutCard`'s item
chip and by a new bare pick, `ItemBadge({ item, onOpen })`, beside `GiftBadge` and `CarrierBadge`
(same contract: the item's picture and name, hover and focus show the tip, pressing opens the same
words in the page's reading, never busy). `CrewPickPage`'s `.slot-item` paragraph becomes an
`ItemBadge` whose press opens `<EntryReading kind="Item" name line={description} />` through the
page's existing `toggle` (`EntryReading` already reads "a carried item"). The `.slot-item` rules in
`book/book.css` reset the button's look so the line looks as now. *Why not the loadout's chip
itself:* the crew pick's line is not changeable, and the pinned chip says "change me" in the kit.

### 4. The wait passage

**Content.** `Challenge` in `content/models.py` gains a required `wait_passage: Text`, documented
as player-only. Each of the eight challenges in `content/data/salt_caravan/challenges/` gets one,
under a YAML comment `# DRAFT wait passage, written by the agent on 2026-11-30 for the owner's
read`; the two fixture challenges in `server/tests/fixtures/content/challenges/` get a short one.
Authoring rule for the implementer: 2-4 sentences, about 200-400 characters, the crew making ready
or the place before them, in the openings' voice; draw only on the challenge's fixed core (name,
opening, signs, stakes); never a variant's facts, a hook, rumour, clue, consequence, wound card or
vignette; no crew member by name (who stands forward varies); no hint of how it will go.

**Kept from the arbiter.** The arbiter's encounter copies the challenge field by field into
`ChallengeCore` (`arbiter/encounter.py`, `extra="forbid"`), and `render_encounter` renders only
that, so the new field never enters the prompt; `PROMPT_VERSION` hashes only the system prompt and
the episode schema (`arbiter/prompt.py:453`), so it does not change; no arbiter, schema or eval
file is touched. A test holds this (Tests). What does change: the content hash
(`content/loader.py`'s `_hash` over the files), so a saved run rolled before logs the existing
"rolled on other content" warning, and an unfinished bake-off run folder will not resume across the
change (`evals/run_folder.py`); both are dev-only.

**Projection.** `ChallengeView` in `api/views.py` gains `wait_passage`, set in `_challenge`. The
view is the fixed core, sent with the threshold ahead (`run.next.challenge`) and a re-read episode,
never for a later threshold (only id, name and picture go out for those), so ADR-0021/0031/0036
hold, and the authoring rule keeps it to what the Challenge spread already shows. Not a setting:
`render.yaml`, `settings.py`, `env.example` and `test_render_blueprint.py` are untouched.

**Client.** `Challenge` in `api/types.ts` gains `wait_passage`. `WaitLeft` draws it after the sent
ribbons on its own placard (`read-s`, italic) on a book wider than 860px, and a `ReadingChip`
(*While they wait*) opening it on a compact book, switched as `CardGifts` switches (`whole-only` /
`compact-only`). `WaitRight` centres its stage on the page (`margin-block: auto` on `.s-wait`
below the ribbons). Rules in `episode/episode.css`.

### 5. The reader: no remembered taps, the new cue, the pace setting

**`episode/reveal.ts`.**
- `Reader.waiting` becomes `owed`: set only where a page's first beat is owed (`initialReader`,
  `opened`), never by a tap. `settle` on a `wait` move returns the state unchanged, so `advance`
  with nothing placed does nothing. `arrive` still settles an owed first beat.
- `cueOf`: `wait` maps to `'loading'` (disabled), `reveal`/`leaf` to `'go-on'`, `turn` to
  `'read-on'`, `none` to null. The `'waiting'` cue goes.
- Tell it all goes: the `tell-all` action, `toldAll`, `Shown.unshown` and `ReaderView.tellAll`.
- All at once: `readsWhole` already ungates a re-reading (`read: Infinity`). The all-at-once reader
  is the same: a new exported `allAtOnce(state)` returns `{ ...state, read: Infinity, owed: false }`
  (leaves kept, so the open leaf stays). `shownOf` then shows every placed beat and the ending once
  endable, and `nextMove` turns leaves and steps only on a tap, which is decision 4 with no new
  branch. Comments say "a re-reading, or the all-at-once pace".

**`settings/pace.ts`** (new). The pace preference: `Pace = 'one' | 'all'`, `usePace()` through
`useSyncExternalStore` on a module-level store so the Settings page and the reader share it,
`setPace(pace)`. Read from and written to `localStorage` under `salt-caravan.pace`, each access in
try/catch (private modes, disabled storage), an unknown value read as `'one'`. This is the
client's first browser storage; it holds a preference the player set, no identifier, so it is not
personal data and needs no consent (the ePrivacy exemption for a function the user asked for).
*Alternatives:* the server (decision 4), or a URL flag (lost on every link).

**`episode/useReader.ts`.** Reads `usePace()`. The live reader starts as `initialReader`, or
`allAtOnce(initialReader)` under `'all'`; during render, as other changes are gathered, a live
reader under `'all'` that is not whole is made whole (switching applies at once); `'one'` never
gates a reader already whole (switching back applies from the next telling, decision 4). `tellAll`
leaves `Reading`. The remembered-turn path (`held.turn`) stays for the untold case it still
serves.

**`episode/EpisodeSpreads.tsx`'s `StepCue`.** `'go-on'`: the ticket with `TapGlyph` (new in
`book/paper.tsx`, inline SVG in the kit's cut-paper line, `aria-hidden`) and class `cue` (the
larger size). `'loading'`: the disabled ticket *The teller goes on…*, class `cue teller`. `'read-on'`:
the link with the glyph, class `cue`. `FootHold` takes the `cue` size too. The nudge is CSS only:
the glyph-and-label are wrapped in a span keyed by the reader's progress (`step`, shown beats,
ending, leaf), carrying class `nudge` while the page is live and the ticket enabled; its animation
has a 6 s delay and repeats every 3 s, so each reveal remounts the span and restarts the count
without touching the button, whose focus `useCarriedFocus` keeps. `@media
(prefers-reduced-motion: reduce)` sets `animation: none`. The *Tell it all* `back` on `StepRight`
goes.

**`settings/SettingsSpread.tsx`.** `SettingsRight` draws a placard *Reading* with a line (*How the
teller tells an encounter*) and a `Pick` (cue *Change*) holding the current pace's name, whose
picker (`usePicker`) offers the two paces with a one-line `sub` each. Rules in
`settings/settings.css`.

### 6. Overflow beats above the image (ADR-0044)

`StepRight` draws, in order: `StepRibbons`; the right `BeatColumn` (beats only); the `Stage`
(`.s-step`, fixed 50bh as now); a new ending room, a `div.cq-slot` of fixed height `--cqroom`
holding the consequence or quiet card on the step's last leaf once shown, empty otherwise. The
consequence's negative top margin keeps it touching the stage, as now.

`BeatColumn` loses `children` and the `.cq-room` sizer: the right column's room is its inner
height (`rightMeasures` no longer subtracts the ending), since the ending's room is now outside it.
The column's height is unchanged in total (the same page less ribbons, stage, ending room and
foot), so `pack.ts` and `measures.ts` need no change and a step packs onto the same leaves as
before. The right column stays top-anchored, so a beat added under the last moves nothing. The
episode.css rules `.rbeats > .conseq…` and `.cq-room` go; `.cq-slot` is added. On a phone the
column above the stage is too short for a beat, as before, so its right page is image and
consequence.

*Alternatives:* bottom-anchoring the right column so its beats sit on the image (a second beat
would push the first up, breaking ADR-0042's "nothing shown moves"); the image at the top until a
beat lands (decision 5).

### 7. Documents

- `concept/decisions.md`: a new entry *Reading polish* (2026-11-30, the owner's request; decisions
  1-8 as the agent's recommendations, awaiting his word until he approves), saying it changes
  "Beats by tap" and "Page turning is animated"; in "Beats by tap", strike through the remembered
  tap, *The teller goes on…* "while a remembered tap waits", *Tell it all*, and the consequence
  "under the stage or under the right page's last beat", each with a pointer to the new entry; in
  "Page turning is animated", note the Go on nudge as the second exception.
- `.claude/skills/narrative-rogue-style/SKILL.md`: the Encounter step and wait items (lines
  ~152-175), the Settings spread (~220), the foot's tickets (~230-231), the page turn's "one
  animation" (~241), Plain actions (~403-405), the don't "Animation other than the page turn and
  small hover lifts" (~552, now naming the nudge), and the file map row (~580, `settings/pace.ts`).
- `.context/decisions/0044-…` and its index line, at implementation (`adr` skill). ADR-0041 and
  ADR-0042 are history and are not edited; ADR-0041's mention of a remembered tap is product
  detail, now changed in `concept/decisions.md`.
- Header comments rewritten where touched (`EpisodeSpreads.tsx`, `BeatColumn.tsx`, `reveal.ts`,
  `useReader.ts`, `SettingsSpread.tsx`, `CrewPickPage.tsx`, `controls.tsx`, `episode.css`).

**Verification by eye**, per `.context/development.md`: the rehearsal arbiter, a server and a Vite
client on free ports of the implementer's own (a temporary, uncommitted Vite config pointing the
proxy at that server), never touching or stopping anything on 8000 or 5173-5175, and never writing
to `server/runs` (a scratch runs folder). At 1440x900 and 844x390: a page turn forward and back,
watching the fold at lift-off and landing; Set out disabled for each reason (hover, Tab, tap) and
on the crew pick; the crew pick's item tip and its reading; the wait spread with a long passage
(written out and the chip); a telling tapped through with taps during loading doing nothing, the
nudge after 6 s, reduced motion emulated; *All at once* switched on mid-telling and off again; a
desktop step whose fifth beat lands on the right page (beats, image, consequence in that order,
nothing moving), and a phone's five-beat step over its leaves. No text under 13px, nothing
scrolls. Clear `.playwright-mcp/` after.

## Changes

| File | Change |
|------|--------|
| `client/src/book/book.css` | `.gutter`'s gradient halves as a custom property; `.lpaper.l/.r` carry their half at the spine edge; `.slot-item` as a button; `.s-step` comment |
| `client/src/book/controls.tsx` | `SetOut` gains `why` (tip, `aria-describedby`, `told` on press); new `ItemTip` and `ItemBadge`; header comment |
| `client/src/book/paper.tsx` | New `TapGlyph` |
| `client/src/challenge/loadout.ts` | New `setOutBlock`; `canSetOut` derived from it |
| `client/src/challenge/ChallengeSpread.tsx` | `SetOut`'s `why` from `setOutBlock` and `still` |
| `client/src/challenge/LoadoutCard.tsx` | Item chip's tip through `ItemTip` |
| `client/src/start/CrewPickPage.tsx` | `.slot-item` becomes an `ItemBadge` opening the item's reading; `SetOut`'s `why`; header comment |
| `client/src/api/types.ts`, `client/src/testing/fixtures.ts` | `Challenge.wait_passage` |
| `client/src/episode/reveal.ts` | `waiting` to `owed` (no remembered tap); `'loading'` cue; Tell it all removed; `allAtOnce` |
| `client/src/episode/useReader.ts` | Pace read and applied; `tellAll` removed |
| `client/src/settings/pace.ts` | New |
| `client/src/settings/SettingsSpread.tsx`, `settings.css` | The *Reading* setting on the right page |
| `client/src/episode/EpisodeSpreads.tsx` | `StepRight`'s order and ending room; `StepCue`'s glyph, size, loading state and nudge span; Tell it all gone; `WaitLeft`'s passage; `WaitRight`'s centred stage |
| `client/src/episode/BeatColumn.tsx` | Right column holds beats only; room no longer less the ending |
| `client/src/episode/episode.css` | `.cq-slot`; `.cq-room` and `.rbeats > .conseq` rules gone; `.cue` size for every foot state; glyph; nudge keyframes and reduced motion; wait passage and centred stage |
| `server/src/narrative_rogue/content/models.py` | `Challenge.wait_passage` |
| `server/src/narrative_rogue/content/data/salt_caravan/challenges/*.yaml` (8) | A DRAFT `wait_passage` each |
| `server/tests/fixtures/content/challenges/*.yaml` (2) | A `wait_passage` each |
| `server/src/narrative_rogue/api/views.py` | `ChallengeView.wait_passage`, set in `_challenge` |
| `server/tests/test_arbiter_prompt.py`, `test_api_views.py`, `test_api_runs.py` | See Tests |
| `concept/decisions.md`, `.claude/skills/narrative-rogue-style/SKILL.md`, `.context/decisions/0044-…`, `.context/decisions.md` | Section 7 |

*`settings/pace.ts`* — *Responsibility:* the reader's pace preference, kept in this browser and
shared by every page that reads it. *Exports:* `Pace`, `usePace`, `setPace`.

## Tests

- `reveal.test.ts` (rework the existing cases): a tap with the next beat not placed changes
  nothing and the cue is `'loading'`; the beat arriving afterwards is not shown until a tap; an
  owed first beat (initial, `open-step`) still appears on arrival; the remembered-tap and
  `tell-all` cases are removed. `allAtOnce`: every placed beat shown as it is placed and the ending
  once the step ends; a tap with beats on a later leaf turns to it without a reveal, then turns to
  where Read on leads; made whole on leaf 2, the reader stays on leaf 2.
- `loadout.test.ts`: `setOutBlock` gives no-one for an empty row, the members without a stance in
  slot order, a member who stayed behind, and null for a ready form; `canSetOut` agrees with it.
- `pace.test.ts`: an unknown or missing value reads as `'one'`; a storage that throws on read or
  write leaves the pace in memory and raises nothing (storage stubbed on `globalThis`).
- `test_arbiter_prompt.py`: for each setup, `render_encounter` never holds the challenge's
  `wait_passage` (while it holds its opening, so the check is not passing on silence).
- `test_api_views.py`: the threshold ahead's challenge carries its content's `wait_passage`, and
  `test_ahead_sends_nothing_…` adds a later threshold's passage to what is never sent.
- `test_api_runs.py`: `_beyond_reach` adds each later challenge's `wait_passage` to the hidden set.

No tests for the CSS (fold shading, nudge, sizes), the tip and setting markup, the glyph, the wait
passages' text, or `StepRight`'s order: checked by eye.

## Out of Scope

- Any change to the arbiter, its prompt, schema, evals or `PROMPT_VERSION`.
- A tip on the ten members of the crew pick's left page.
- Moving the rest of the Turn spread's rules from `book.css` into `episode.css` beyond those this
  plan rewrites.
- A disabled cue on the wait spread itself (it keeps *The crew step up…*).
- Other settings, or syncing the pace across devices.
