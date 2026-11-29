---
plan-id: tap-to-reveal-beats
title: Beats revealed one at a time by tap, click, Space or Enter, each landing in its final place on the step's spreads
status: approved
created: 2026-11-30
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: [accessibility]
decisions:
  - id: ADR-0041
    title: The reader's place in a telling is client state held above the page turn, and a step's extra spreads are leaves of one route
    status: proposed
    context: Gated beats and a step that spans several spreads must survive page turns, draw each turning frame as it was, and never change what the URL names.
    decision: A pure reducer (episode/reveal.ts) held by one hook in ShownBook; its snapshot travels in PageTurn's frame value and the leaf in the frame key, never in the hash.
  - id: ADR-0042
    title: A step's beats are packed into fixed top-anchored columns from measured heights
    status: proposed
    context: Beats must appear in their final place without moving earlier ones, and a phone's spread holds only about two.
    decision: Measure each beat in a hidden probe and the columns' room, then pack greedily into the left page, the right page under the stage (room kept for the consequence), then the next leaf; scrolling stays only as a safety net.
type: feature
complexity: complex
---

# Beats revealed one at a time, each in its final place

Confirmed by Odin Mühlenbein on 2026-11-30: every decision this plan states (he chose the recommended option on the first beat of a page coming free, a long step turning the page instead of scrolling, and the consequence as its own tap).

The owner's request, 2026-11-29: "For revealing encounter story beats, make the user tap (mobile),
click/press SPACE/ENTER (desktop). Figure out where the beats will appear for each page so they can
appear where they belong, one after the other."

## Problem

A step's beats appear the moment the server streams them, all into the left page's beats column,
which spaces them evenly (`justify-content: space-evenly`, then `margin-block: auto` in `book.css`),
so every new beat moves the ones already there, and past three or so the column scrolls. On a phone
(844x390, a 722px book, 344px pages) the left page holds about two beats, so most steps scroll
there. The reader cannot set the pace, and the story jumps as it arrives.

## Owner decisions to confirm (agent's recommendations)

Each line is a behaviour the owner may change; the plan is written to the recommendation.

1. **A tap ahead of the stream is remembered, once.** If the player taps when the next beat has
   not arrived, it appears the moment it arrives; a second tap while waiting adds nothing. A beat
   that arrives with no tap waiting waits for one. *Why:* ignoring the tap feels broken, and
   letting arrivals flow on their own after catching up would take the pace back from the reader.
   Alternative: a tap counts only if something is there (tap again after it arrives).
2. **A page never opens empty.** The telling's first beat appears on its own when it arrives
   after the wait (the player has just waited about 9 s), and a turn to the next step, or to the
   next leaf of a long step, brings that page's first beat with it. Every other beat, and each
   consequence, needs a tap. Alternative: every beat, the first included, needs a tap.
3. **The consequence is its own tap**, after the step's last beat, landing on the right page
   under the stage (or under the right page's last beat). The next tap turns to the next step,
   as Read on does; Read on itself appears only once the consequence is shown.
4. **The last step's tap turns to *After the threshold*** once it is told. Taps do nothing on
   that spread: *The road goes on* moves the run, so only its own button does.
5. **Re-reading from History shows each step whole**, nothing gated; a tap turns to the step's
   next leaf, then its next step, as live.
6. **A reload mid-telling** shows the steps before the open one whole and the open step from its
   first beat. Opening a later step by its address reveals the steps before it.
7. **A step too long for its spread continues on the next spread** (a leaf turn, the same page
   turn as between steps). This changes the earlier rule "no page scrolls except an episode step's
   beats" to "no page scrolls" (`concept/decisions.md`, "Book structure"); scrolling remains only
   for a single beat taller than a whole column, which the arbiter's one-line beats should never
   reach. Alternative: keep scrolling on a phone and paginate only the desktop.
8. **The affordance:** at the right page's foot, where Read on later appears, a plain ticket
   *Go on* while more of the step is to come, which reads *The teller goes on…* (italic, disabled)
   while a remembered tap waits for the stream; at the foot's left, *Tell it all* while beats of
   the step have arrived unshown. Taps work anywhere on the step's pages, so the ticket is a cue
   and the keyboard's and screen reader's control, not the only target. No animation: a beat
   simply appears ("episodes stay still").
9. ***Tell it all* reveals the step on show**, not the whole telling, so steps and their
   consequences keep their order as reading units.

## Approach

### The sequence and the reader's place (pure)

A telling, as `playback.ts` builds it, is read as one ordered sequence: for each step its beats,
then its ending (the consequence, or the quiet slip when it has none). The reader's place is how
far into that sequence they have read, plus one remembered tap, plus the leaf open on each step.
`episode/reveal.ts` holds it as a reducer with these actions: `arrive` (playback grew or a beat was
measured; consumes a remembered tap; reveals a page's first beat per decision 2), `advance` (a
tap), `tell-all`, `open-step n` (a step opened by Read on, a tap, its address or a reload: reveals
the steps before it whole and, per decision 2, its first beat), `leaf-back`, and `reset` (a retold
telling or a new threshold; `restarts` and the run's position change). `nextMove(reader, playback,
shownStep, slots)` says what a tap does: reveal the next part, turn to a later leaf with its first
beat, turn to the next step or the told page (`readOn`, now also requiring the step's ending to be
shown), remember the tap, or nothing. **A beat counts as arrived only once it is placed** (has a
slot from `pack`, below): a tap whose next beat is streamed but not yet measured is remembered
exactly like a tap ahead of the stream, so a beat is never shown before its place is known. An
untold telling stops the gating: Read on to the told page appears at once, as it does today. A
re-reading is the same reader with everything revealed (decision 5), so only its leaves move.

`playback.ts` and `reading.ts` stay as they are; `reveal.ts` calls `readOn` and adds the
ending-shown condition.

### Where each beat lands (ADR-0042)

Reckoned at 1440x900 and 844x390 from `book.css` (verify by eye):

| | Desktop 1440x900 | Phone 844x390 landscape |
|---|---|---|
| Book, page | 1306px, pages 653x816 (`--bh` 8.2px) | 722px (ratio 2.1), pages 361x344 (`--bh` 3.4px) |
| Left page | running head, *The second step*, title cartouche, then the beats column (about 620px): beats stacked from the top, a beat's height its picture (17bh, about 139px) or its placard, whichever is taller, about 4 | the same, about 240px: about 2 |
| Right page | ribbons, the stage (50bh, 408px), then a beats column under it with room kept for the consequence (about 210px left): about 1 more beat | the stage (172px) leaves about 70px after the consequence's room: no beat; it holds the stage and the consequence |
| Spread | about 5 beats, the arbiter's maximum (`MAX_BEATS_PER_TURN`), so desktop rarely needs a second leaf | about 2, so a 5-beat step takes 3 leaves |

Portrait phones get the same packing on their small book; the book is designed to be held
sideways (`concept/decisions.md`, "Book structure"), so portrait gets no layout of its own.

Mechanism: both columns are top-anchored (`justify-content: flex-start`, a fixed gap; the even
spacing and auto margins go), so a beat appended under the last never moves those above. On a page
in PageMode `live` (`book/pageMode.ts`; never a `still` page or a `copy` on the turning leaf),
live telling and re-reading alike, a probe inside the left column renders every arrived beat of
the step at the column's width: absolutely positioned, `visibility: hidden`, `aria-hidden` and
`inert`, so nothing in it is seen, read out or focusable. A `ResizeObserver` on the probe and both
columns, read in a layout effect so it lands before paint, reports each beat's height, the left
column's height, the right column's height less the consequence's room (a CSS length per layout,
tuned so a two-line consequence card fits), and the gap. Both pages are half the book with
mirrored padding, so the two columns are equally wide; the by-eye check confirms it, and if they
differ the right column gets a probe of its own.

`pack` assigns each measured beat a slot in reading order: leaf 1 left, leaf 1 right, leaf 2 left,
and so on. A beat goes in the current slot if it fits, else the next; an empty left slot always
takes a beat, even one taller than it (that column then scrolls, the safety net); a right slot
takes one only if it fits. Packing stops at the first unmeasured beat: it and every beat after it
get no slot yet, which `reveal.ts` reads as not yet arrived. Greedy packing is prefix-stable, so a
beat arriving later never moves one placed before it. Measures are kept per episode and step in
the hook, so the incoming `still` page of a turn draws with the measures its probe took while the
beats arrived; after a reload the first live render measures before paint, so nothing jumps. A
resize or a late webfont repacks everything, which may move beats once; that is a resize, not a
reveal. The consequence lands on the right page of the step's last leaf, under the stage or the
beats there, in the room kept for it; on a continuation leaf the right page keeps its ribbons and
stage, and the consequence appears only on the last leaf.

A continuation leaf's left page has the running head and *The second step, continued* (the
`[data-start]` heading the page turn focuses), no title cartouche, then its beats, and an
*Earlier* ticket at its foot's left that turns back a leaf.

Alternatives considered: hidden placeholders measured in the flow as they arrive (cannot place a
beat on a leaf not on screen, which a phone needs constantly); a fixed number of beat slots per
layout in CSS (beat heights vary with their line's length); shrinking the pictures to fit every
beat (the count is unknown while the stream runs, so earlier beats would reflow); keeping the
scroll (what the owner asked to end).

### Where the state lives (ADR-0041)

One hook, `episode/useReader.ts`, called in `ShownBook` (`App.tsx`), holds the reducer for the live
telling, the leaf on show for each re-read step, and the measured heights and room, keyed by
episode (`live`, or `past-<k>`) and step. For a re-reading route it reads the episode through
`usePast`, whose module-level cache it shares with the pages (`history/usePast.ts`), so it needs no
fetch of its own. It returns a snapshot (`ReaderView`) and the callbacks `advance`, `tellAll`,
`leafBack`, `measure`.

- **Frames.** The snapshot joins the frame value (`Spread` gains `view`; `useSpread` compares it
  too) so PageTurn redraws in place on a reveal and a turning frame draws its pages as they were.
  The frame key becomes `spreadKey(shown)` plus `·<leaf>` from leaf 2 on. The hash never names a
  leaf.
- **Direction.** `direction` ranks two frames of one route as equal and so turns forward
  (`route.ts`). `ShownBook`'s `forward` callback therefore compares the frames' leaves first when
  both frames draw the same route: a higher leaf turns forward, a lower one (*Earlier*) back; any
  other pair goes to `direction` as now.
- **Navigation.** `App` passes `navigate` to `ShownBook`, which hands it to `useReader`: a tap or
  key whose `nextMove` is a turn to the next step or the told page navigates to the route the
  episode's `links.to` names (`toHash` live, the `past-…` hash on a re-reading), as Read on would.
- **Opening a step.** `useReader` dispatches `open-step` when the shown episode route's hash
  changes, checked during render as `App` already checks `lastStep`, so Read on, a tap, an
  address and a reload all pass the same way.
- **Pages.** `spreadPages` takes the reading (snapshot plus callbacks) as a fourth argument and
  hands it to the step pages, live and re-read (`PastSpread`).

Alternatives considered: the leaf in the hash (`#step-2-2`), rejected because how many leaves a
step has depends on the measured layout, so `route.ts` would need the DOM and an address from a
desktop would mean nothing on a phone; the reveal state in `useRun` beside the playback, rejected
because `useRun` holds the server's state and the leaves need DOM measures; a React context
instead of the frame value, rejected because the outgoing frame of a turn would draw the new
state.

### Input

- **Keyboard:** one `keydown` listener on `window` while a step spread (live or re-read) is open:
  Space or Enter, not repeated, without modifiers, not already handled, with focus on the body or
  on a non-interactive element in the pages (the title the page turn focuses is one), and not in
  a picker or reading (`.picker`), goes on and calls `preventDefault`, so Space never scrolls.
  Focus on a link, button, chip, tab or form control keeps its own Space and Enter, so Read on,
  *Go on*, *Tell it all* and the tabs fire once, natively. Tab is never touched.
- **Tap and click:** a `click` on a step spread's page that is not on or in an interactive
  element, a picker or a reading, and not the end of a text selection, goes on. Clicks on the
  tabs or outside the pages do nothing. Both inputs work on every device; nothing detects one.
- During a page turn the pages are inert (`Book.tsx`), so no click reaches them; a key press
  mid-turn goes on as usual and the incoming page redraws.

### Accessibility

- A visually hidden `aria-live="polite"` region in `ShownBook`, outside the pages (copies on the
  turning leaf are hidden already), announces each revealed part: the beat's speaker and line, the
  consequence's words, or the quiet slip's; *Tell it all* announces the lines it revealed, in order.
- *Go on*, *Tell it all* and *Earlier* are `Ticket` buttons (`book/controls.tsx`, which already
  takes `disabled` for *The teller goes on…*), so keyboard and screen-reader users have a control
  with a name. Unshown beats are not rendered in the columns at all, and the probe is hidden from
  assistive technology, so nothing unread is in the accessibility tree.
- Reduced motion: reveals have no motion to reduce; leaf and step turns use PageTurn's existing
  crossfade.

## Changes

| File | Change |
|------|--------|
| `client/src/episode/reveal.ts` | New. |
| `client/src/episode/pack.ts` | New. |
| `client/src/episode/useReader.ts` | New. |
| `client/src/episode/advanceInput.ts` | New. |
| `client/src/episode/BeatColumn.tsx` | New; `Beat`, `BeatPicture` and `BEAT_LOOK` move here from `EpisodeSpreads.tsx` unchanged. |
| `client/src/episode/EpisodeSpreads.tsx` | `StepLeft` draws its leaf's left `BeatColumn` (with the probe when its PageMode is `live`) or, from leaf 2, the continuation header and *Earlier*; `StepRight` draws the right `BeatColumn` under the stage, the ending only once revealed and only on the last leaf, and at the foot *Go on* / *The teller goes on…* / Read on (now gated on the ending shown) and *Tell it all*. `Episode` gains the reading. The header comment is rewritten for the new layout. |
| `client/src/book/Spreads.tsx` | `spreadPages` and `historySpread` take the reading and pass it to the step pages. |
| `client/src/history/PastSpread.tsx` | Passes the reading into `episodeOf` (re-read: everything shown, leaves as the reader's). |
| `client/src/App.tsx` | `App` passes `navigate` to `ShownBook`; `ShownBook` calls `useReader`, adds `view` to `Spread`, builds the frame key with the leaf, compares leaves in `forward` for frames of one route, renders the live region. |
| `client/src/book/book.css` | The Turn spread's `.beats` rules: top-anchored with a fixed gap (the `space-evenly` and `margin-block: auto` go); the comment over `.fit` says beats paginate and scroll only as a safety net. |
| `client/src/episode/episode.css` | The right page's beats column and the consequence's room per layout, the probe, the continuation header, *Go on* and *Tell it all*, the visually hidden live region. |
| `concept/decisions.md` | Once the owner confirms: a new entry, "Beats by tap", recording decisions 1 to 9, and "Book structure" amended (decision 7: no page scrolls). |
| `.claude/skills/narrative-rogue-style/SKILL.md` | The Encounter step item of the Spreads list, the wait and re-reading items, and the *Page turn* section describe the reveal, the leaves and the cue. |
| `.context/development.md` | The by-eye line "no block but a step's beats may scroll" becomes "no block may scroll; a long step continues on its next leaf". |
| `.context/decisions/0041-…`, `0042-…`, `.context/decisions.md` | The two ADRs, written at implementation. |

*`reveal.ts`* — *Responsibility:* the reader's place in a telling: which parts are shown, the
remembered tap, the leaf open on each step, and what a tap does next. *Exports:* `Reader`,
`initialReader`, `reader` (the reducer), `nextMove`, `shownOf` (a step's shown beats, whether its
ending is shown, its leaf, whether more is to come).

*`pack.ts`* — *Responsibility:* which page of which leaf each of a step's beats lands on, from
their measured heights and the room the step's columns have. *Exports:* `Room`, `pack`,
`leavesOf`.

*`useReader.ts`* — *Responsibility:* holds the reader for the live telling and the leaves of
re-read steps, takes the pages' measures, packs them, listens for the go-on keys, navigates on a
turn, and hands the book a snapshot with its callbacks. *Exports:* `useReader`, `Reading`,
`ReaderView`.

*`advanceInput.ts`* — *Responsibility:* whether a key press or a click on the book means "go on"
rather than belonging to a control, a picker or a text selection. *Exports:* `goesOnKey`,
`goesOnClick`.

*`BeatColumn.tsx`* — *Responsibility:* one page's column of a step's beats: draws the shown beats
packed onto it and, on a live page, measures its room and (left page) the step's beats in the
probe. *Exports:* `BeatColumn`.

## Tests

Vitest, pure, in the pattern of `playback.test.ts` and `reading.test.ts`:

- `reveal.test.ts`: the sequence of a telling (beats then ending per step, a step with no
  consequence ending in the quiet slip); a tap reveals the next placed part; a tap with nothing
  placed is remembered, and only one; an arrival or a measurement consumes it; a streamed but
  unplaced beat is not shown; the telling's first beat appears once placed, every other beat
  waits; the ending is its own part; a tap on a step fully shown turns to the next step (and to
  the told page only once told); a tap that reveals a beat on a later leaf turns to that leaf;
  `leaf-back`; `tell-all` reveals the step on show only; `open-step n` reveals the steps before n
  and n's first beat; `reset` on retold; untold stops the gating; a re-reading shows everything
  and its taps only move leaves.
- `pack.test.ts`: beats fill the left slot then the right then the next leaf; the gap counted
  between beats only; prefix stability (packing n+1 beats keeps the first n slots); a beat taller
  than any column takes an empty left slot alone; a right slot too small for any beat stays empty;
  no measures, or an unmeasured beat, leaves it and every later beat without a slot; `leavesOf`.
- `advanceInput.test.ts`: Space and Enter go on; a repeat, a modifier or a handled event does not;
  a target in an interactive element or a picker does not (target as a stub with `closest`); a
  click ending a text selection does not.
- The leaf comparison in `ShownBook`'s `forward` is small enough to sit in `reveal.ts` as a pure
  helper with one test (higher leaf forward, lower back, different routes deferred).

No tests for the CSS, the copy of the cues, or the live region's markup.

**By eye**, per `.context/development.md`: the rehearsal arbiter, the server and a Vite client on
free ports of the agent's own (a temporary, uncommitted Vite config pointing the proxy at that
server, as earlier checks did), never touching or stopping anything on 8000 or 5173–5175. At
1440x900 and 844x390 (and 1280x720): a three-step telling tapped through, then clicked, then by
Space and Enter with focus on the title, on Read on and on a tab; a remembered tap during the
wait; a five-beat step on the phone across its leaves and back with *Earlier* (turning back); *Tell
it all*; a reload on step 2; a re-reading; no beat ever moves once shown, nothing scrolls, no text
under 13px, both columns equally wide, and the cue never covers the ribbons or the consequence.
Clear `.playwright-mcp/` after.

## Out of Scope

- A setting to show beats without tapping (an accessibility preference for the whole game); worth
  a follow-up if playtests ask for it.
- Any server change: the stream, its pacing and the hidden-threshold rules (ADR-0021, ADR-0036)
  stay as they are.
- A portrait layout for phones.
- Gating anything on *After the threshold* or the wait spread's content.
- Moving the remaining Turn-spread rules from `book.css` into `episode.css` beyond the beats rules
  this plan rewrites.
