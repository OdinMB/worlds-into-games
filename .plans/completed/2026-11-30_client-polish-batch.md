---
plan-id: client-polish-batch
title: Client polish - a random draw that only fills the crew pick, rite and custom as slots, unset stances marked, and the encounter summary reworked
status: implemented
created: 2026-11-30
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: []
decisions:
  - ref: .context/decisions/0043-chosen-rite-and-custom-in-fixed-slots.md
type: feature
complexity: complex
---

# Client polish: crew draw, rite and custom slots, unset stances, the encounter summary

Archived on 2026-11-30.

Confirmed by Odin Mühlenbein on 2026-11-30: every decision this plan states (he chose the recommended option on rite and custom side by side, the encounter's own plate on the left, and the crossing moved to the right page).

The owner's request, 2026-11-30, verbatim:
"crew selection: clicking random should show 5 random crew members, with players still having to
confirm the selection manually.
encounter loadout: Give Rite and Custom slots like crew slots that are then filled with the selected
choice and its details. No bullet list for rite and custom, and no details below/separate from the
choices.
Highlight stances that are yet to be set.
encounter summary
- no "after the treshold"
- encounter image on the left
- what the crew said with crew member images"

## Problem

*Draw five at random* on the crew pick starts the run at once (`CrewPickPage` calls
`onBegin(RANDOMIZE)`), so the player never sees or confirms the five. On the Challenge's right page
the rite and custom are label-plus-chip rows (`.prep-row`) with the chosen pieces' words on separate
slips under them (`ChosenPrep`), which the owner wants as slots like the crew cards; a forward
member without a stance is easy to miss (its chip shows a faint `· · ·`); and the spread after a
crossing is labelled *After the threshold*, keeps its picture on the right and names the speakers of
*What the crew said* in words only.

## Approach

Four independent client changes, one commit each, in this order (cheapest first). No server change.

**1. The random draw fills the five slots.** A new pure `drawFive(crew, random = Math.random)` in
`start/crewPick.ts` returns five distinct ids drawn from the ten (a partial Fisher-Yates shuffle).
The ticket sets `picked` to it; *Set out with these five* stays the only way to begin. Each press
draws a fresh five and replaces the whole pick, manual picks included. `RANDOMIZE` goes from the
client (no caller left); the server's `{ randomize: true }` request and the `NewRunRequest` union
stay, since the server still accepts it. Focus stays on the ticket. The ticket stays disabled while
`busy`, so a pick cannot change under a request in flight.

**2. Rite and custom as slots** (new `challenge/PrepCard.tsx`). Under the three crew cards, two
cards side by side (one row of two, each half the page's width), on the crew cards' paper and
turn, each opening with its small label, *Rite* and *Custom*. A card's picker chip (`Pick`, cues
*Change rite* / *Change custom* as today) carries the piece's cut-out as its `before` and its name,
both names in IM Fell English SC (today only the rite's chip has that face, `book.css:424`; a piece's
name is SC everywhere else); an empty card carries a small `EmptyNiche` and *Add a rite* / *Add a
custom* in mid italic.

On a book wider than 860px a filled card writes the piece's words inside it under the chip, clamped
to the card's room (`line-clamp`, tuned by eye at 1440x900 and about 960px). The mechanism is the
card's own `@container book (max-width: 860px)` rule in `challenge.css` hiding the words, **not**
`whole-only`, which hides up to 1100px on the Challenge (`book.css:774`). The whole words are also in
the chip's tip (`TipWords`, as the item chip does, ADR-0039) and in the picker's `about` line, so a
tap reaches them and nothing is hover-only. The paragraph on the card is `aria-hidden` only while the
chip is a button with that tip; while a threshold is told the chip is still (`opens()` returns null,
`Pick` draws no button or tip, `controls.tsx:110-118`), and the paragraph is then left readable. On a
compact book a card shows the cut-out and name only (no room at 844x390); its words are a tap away in
the picker's `about` line, and while a threshold is told they are on the Rites & Customs spread, as
today below 1100px.

Both cards have a fixed height (`calc(var(--bh) * n)`, not content-driven), empty or filled, so
choosing a rite or custom moves nothing; today the slips appearing shrink the crew figures (the crew
row is `flex:0 1 auto`), so this also ends a shift that existed. `ChosenPrep`, the `.prep-row`
markup and its rules, and the `.chosen` slip rules go; the Rites & Customs spread still marks what is
chosen. *Why a new file:* drawing a prep slot (empty or filled, words, tip, fixed room) is its own
unit beside `LoadoutCard.tsx`, which draws a crew card; `ChallengeSpread.tsx` keeps wiring the
pickers. New rules go in `challenge/challenge.css` (ADR-0035's split), not `book.css`.

*Alternatives considered:* the cards stacked full-width (taller, and the page's room goes to the
crew's figures); a card that grows with its words (moves the page when choosing, against the owner's
no-shift rule); words only above 1100px as today (leaves 860-1100px with none, when a clamped
excerpt fits).

Recorded as ADR-0043 (`.context/decisions/0043-chosen-rite-and-custom-in-fixed-slots.md`), which
narrows ADR-0026.

**3. Unset stances marked.** On a filled card whose `slot.stance` is null, the stance chip gets an
`unset` class: its paper turns ochre (the kit's warm "wants your hand" colour, as a picked tag on the
crew pick) and its `· · ·` terracotta; its cue and its picker's title read *Choose a stance* instead
of *Change stance* (`chooseStance` in `ChallengeSpread.tsx` picks the title by `slot.stance`); its
accessible name says *no stance yet*. Same size and words as now, so nothing moves. Shown whenever a
stance is missing, not only after an attempt to set out (Set out is disabled until then, so there is
no attempt to react to). *Alternatives considered:* terracotta paper with sand words (the bad
consequence card's look, read as harm); a pulse (the game has no animation but the page turn).

**4. The encounter summary** (the told spread, `ToldLeft` / `ToldRight` in
`episode/EpisodeSpreads.tsx`, used live and when re-read from History).
- *After the threshold* goes from both pages: the left page's step label over the cartouche and the
  right page's running head. The cartouche with the challenge's name stays as the spread's title and
  the left page keeps the challenge's name as its running head; the right page has none. The route
  and hash (`told`, `#...-told`) and the code's name "the told page" stay; the documents call it *the
  encounter summary*, the owner's words. *Reading of "no after the threshold":* the label and head
  go, and no new heading replaces them; renaming them was the alternative, but the owner asked for
  none.
- *The encounter's picture on the left:* the challenge's own plate on its stage (`Stage` with
  `s-turn s-told`, as the wait and step pages draw it), between the cartouche and the epilogue. It
  gives way first when the epilogue runs long: `.v-told.l .s-told{ min-height:0 }` overrides the
  stage's floor (`book.css:147`, `min-height: 8bh`), and `@container (max-height: 22px){ .s-told > *
  { display:none } }` hides the whole stage once squeezed, as `.s-ch` does (`book.css:344,347`).
  *Reading of "encounter image":* the challenge's plate, not the arbiter's told picture
  (`told.picture`, which can be a crew member's or an item's picture and would then repeat a face
  the right page now shows beside its words). History's entry keeps showing the told picture.
  Alternative: move the told picture as it is, falling back to the plate.
- *An untold threshold:* the left page keeps the cartouche and the stage; the untold line
  (`UNTOLD`) moves to the right page, above its *Set out again* foot, so neither page is empty.
- *The crossing* moves to the top of the right page, above *What the crew said*, so the left page's
  picture keeps real room under a 560-character epilogue (today's left page already runs 7px short
  at an 870px book without a picture). The right page lost its picture, so it has the room. It keeps
  its compact *Read* chip. The 860-960px left-page squeeze rule in `episode.css` (lines 48-54), which
  existed only for epilogue plus crossing, is dropped; the long-epilogue type rule (lines 42-46)
  stays, its comment reworded (it now keeps the picture its room). Alternative: keep the crossing
  under the epilogue with the picture squeezed out on long epilogues, which defeats the request.
- *What the crew said with pictures:* each line beside the speaker's bust, a small cropped figure
  from `crewArt` (the crop the compact loadout cards use: image at about 205% height from the top),
  on the same placard, the name and words beside it; the same in the compact reading.
- *`said.ts` gains a floor per speaker* (a logic change): beside a bust a speaker takes at least the
  bust's height whatever the words' length, so `saidIsLong` counts each speaker as
  `max(BUST_LINES, wrapped text lines)`. `BUST_LINES`, `LINE_CHARS` (narrower now, beside the bust)
  and `COMPACT_LINES` (the page now has the crossing chip above, not a picture) are measured at
  844x390. The existing calibration test (`said.test.ts:46-60`: three lines of about 130 characters
  stay written out on a compact page) is a product expectation and must keep passing; if the busts
  make that impossible at 844x390, make the bust smaller on a compact book rather than weakening the
  test, and say so in the report.

**Documents.** `concept/decisions.md`: a new entry *Client polish* (2026-11-30, the owner's
decisions relayed, with the readings above named as the agent's and awaiting his word), saying it
changes "Book structure", "After the threshold: a summary, and no reveal" and "Book polish, second
pass"; and in place, struck through with a pointer to it: *After the threshold* in "Book
structure"'s running heads (line 34); "the told picture, smaller, at the top of the right page" and
the crossing's place in line 38; "the chosen rite and custom are each written out on a slip across
the page" and "under the told picture" in line 39. `.claude/skills/narrative-rogue-style/SKILL.md`:
the Challenge spread (rite and custom slots, lines 125-129), the font table row (line 72) and the
"Desktop full, phone taps" paragraph (line 96) that name the chosen rite's words, the Folios bullet
(lines 213-214, *After the threshold* among the running heads), the clickable chip (*Add a rite*,
the unset stance, lines 269-275), the crew pick (lines 309-315), and the told spread's paragraph
(lines 168-178). Stale code comments are rewritten where touched, including `book.css:786` ("the
rite and the custom on two short rows") and `episode.css:42-44`. ADR-0036 is history and is not
edited.

**Verification by eye**, per `.context/development.md`: the rehearsal arbiter, a server and a Vite
client on free ports of the implementer's own (a temporary, uncommitted Vite config pointing the
proxy at that server, as earlier checks did), never touching or stopping anything on 8000 or
5173-5175, and never writing to `server/runs` (a scratch runs folder). At 1440x900 and 844x390 (plus
about 960px wide for the clamp): the draw pressed twice, then a manual change, then Set out; a
Challenge with no rite/custom, then each chosen, then changed, with nothing moving (compare
screenshots); an unset stance on one card of three; a summary with a short and a 560-character
epilogue, three short and three long speakers, a crossing with every kind of line, an untold
threshold, live and re-read. No text under 13px, nothing scrolls. Clear `.playwright-mcp/` after.

### Decisions for the owner to confirm (agent's recommendation in each)

1. **The draw replaces the whole pick, each press a fresh five** (recommended), rather than filling
   only the empty slots around manual picks.
2. **Rite and custom as two half-width cards side by side, fixed height, words clamped inside on a
   wide book and name-only on a phone** (recommended), rather than full-width cards or cards that
   grow with their words. Labels become *Rite* and *Custom* (today *Before the threshold* and
   *Custom*); the empty rite reads *Add a rite* (today *No rite*).
3. **An unset stance is an ochre chip with terracotta dots and the cue *Choose a stance***
   (recommended), rather than a terracotta warning chip.
4. **"No after the threshold" removes the label and head with no replacement**; the spread keeps
   the challenge's name as its title (recommended).
5. **The encounter image is the challenge's plate on its stage**, not the arbiter's told picture
   (recommended).
6. **The crossing moves to the right page above what the crew said** (recommended), so the picture
   keeps its room on the left.

## Changes

| File | Change |
|------|--------|
| `client/src/start/crewPick.ts` | New `drawFive(crew, random)`; `RANDOMIZE` removed; header comment (no longer "from the run's seed") |
| `client/src/start/crewPick.test.ts` | Tests for `drawFive` |
| `client/src/start/CrewPickPage.tsx` | The ticket sets `picked` to `drawFive(catalogue.crew ids)`; header comment |
| `client/src/challenge/PrepCard.tsx` | New: one rite or custom slot, empty or filled |
| `client/src/challenge/ChallengeSpread.tsx` | `ChosenPrep` and the `.prep-row` chips replaced by two `PrepCard`s; `prepPicker` gains `about` (the chosen piece's words); `chooseStance`'s title follows an unset stance; header comment |
| `client/src/challenge/LoadoutCard.tsx` | `FilledCard`'s stance `Pick`: `unset` class, cue *Choose a stance* and label while `slot.stance` is null; header comment |
| `client/src/challenge/challenge.css` | Prep card rules (row of two, fixed height, picture, SC name, words clamp and their compact hiding); unset stance rule; `.chosen` rules removed |
| `client/src/book/book.css` | `.prep-row` rules (418-424, 806) and `.v-challenge.r .chosen` (434) removed; comments at 760-770 and 786 updated; told rules (502-514): `.v-told.r .h-pic` and its hide rule go, the crossing's and read-pick's placement follows its move to the right page |
| `client/src/book/Article.tsx` | Header comment: no longer draws the Challenge's chosen rite and custom |
| `client/src/episode/EpisodeSpreads.tsx` | `ToldLeft`: label gone, stage with the plate between cartouche and epilogue, `TheCrossing` and the untold line move out; `ToldRight`: head and picture gone, the untold line, or `TheCrossing` then `WhatTheCrewSaid`; header comment |
| `client/src/episode/TheCrossing.tsx` | Header comment (on the right page, above what the crew said) |
| `client/src/episode/WhatTheCrewSaid.tsx` | `Lines`: each line beside the speaker's bust; header comment |
| `client/src/episode/said.ts` | `saidIsLong` counts each speaker as at least `BUST_LINES`; constants re-measured; header comment |
| `client/src/episode/said.test.ts` | New case for the bust floor; calibration test kept as is |
| `client/src/episode/episode.css` | The told left page's stage (min-height override, hide rule); the said busts' layout (wide, compact, reading); the 860-960px left-page rule dropped; epilogue comment |
| `concept/decisions.md` | New *Client polish* entry; strikes in lines 34, 38 and 39 |
| `.claude/skills/narrative-rogue-style/SKILL.md` | The screens above as built, at the lines listed under Documents |

*PrepCard.tsx* — *Responsibility:* draws one rite or custom slot on the Challenge's right page,
empty or filled, at a fixed height. *Exports:* `PrepCard`.

## Tests

- `crewPick.test.ts`: `drawFive` returns five distinct ids, all from the given crew; with an
  injected `random` it is deterministic and two different sequences give different fives; the
  result passes `canBegin`.
- `said.test.ts`: three one-line remarks count as `3 * BUST_LINES`, not 3 (a debrief of short lines
  that the bust floor makes too tall is long); the existing calibration case (three lines of about
  130 characters stay written out) still passes.

No tests for the CSS, the slot markup, the cue copy or the summary's layout: they are checked by eye.

## Out of Scope

- The server's `{ randomize: true }` request (still accepted, now unused by the client).
- Changing what the arbiter writes, including its told picture.
- Moving the rest of the Challenge's and the episode's rules out of `book.css` beyond those this
  plan rewrites.
- The Rites & Customs spread's chosen marking.
