---
status: implemented
type: feature
complexity: complex
---

# First playable, milestone 4: the run's frame, and ready to playtest

Archived on 2026-11-27.

Milestone 4 of `.plans/completed/2026-11-25_first-playable.md` ("Milestones", M4, and questions
17 to 20), on top of milestone 3 and its compact pass (`.plans/completed/2026-11-26_first-playable-m3.md`).
The look is the style kit's (`.claude/skills/narrative-rogue-style/`); ADR-0024 holds: the book's
classes live in `client/src/book/book.css`, and components carry them. `ashoka-engineering` is not
loaded in these sessions, so the header follows the repository's own plans (no decision stubs);
each decision is in the Approach with its alternatives and reason.

Approved by Odin on 2026-11-27 ("Approve and build"), with the spend cap at $0.10 and every
behaviour choice above as written, and his word to push `main` when the milestone is done.

Reviewed on 2026-11-27 by three reviewers (simplicity, architecture, a cold correctness read);
their findings are folded in: the book's data becomes an open-or-ended pair instead of letting an
ended run pass as open, the server does not hold the committed loadout (the wait reads the form
the client sent), a re-reading carries the full challenge and the playback keeps the aftermath
apart from the run after it, re-read pages are components that share one fetch, the spend cap
reaches the routes as a dependency, and the run-end log line has one writer.

## Problem

The game plays a whole road in the book, but its frame is unfinished. A run's end is a plain page
outside the book, with the road's entries scrolling in place; a crossed threshold can never be
read again, though every episode is stored whole; the nine seconds before the first beat show one
line, *The crew step up…*; a player who wants a fresh crew must finish the road first, since a new
run over an open one is refused; and nothing has yet played a whole road in the server's own tests,
or put a run's total spend in the log, so the owner's first live run would be the first time
anyone sees what a run costs.

## Approach

**What the player sees.**

- **The run end is a spread of the book** (`#end`), turned to like any other, with two tabs:
  *History* and *The End* (in the Challenge tab's place; Camp is gone, the road is over). Once the
  run has ended every route but History, the re-readings and `#end` resolves to `#end`.
  - Left page: the cartouche (*The City* or *The Road Ends*), the end line as today (*The caravan
    reaches the city before the gates close.* or *Too few can walk on. The road ends at <name>.*),
    then the crew in camp-line order, each with their figure and one fixed line: *<Name> walks in
    at the gates.* when the caravan arrived, *<Name> still walks.* when the road ended, and *<Name>
    stayed behind at <threshold>.* for each lost member (question 19's line, never a death). Foot:
    the plain ticket *Set out again*, which opens the crew pick as today.
  - Right page, *The Road So Far*: one line per crossed threshold, in road order: its ordinal and
    name, then a sage diamond per gain and a terracotta cross per loss, nothing written out. Each
    line is a link to that threshold's re-reading. The gains, losses, what was given up and the
    night's jobs stay on the History pages. Eight lines fit a page at 844x390 with room to spare,
    so the road no longer scrolls; a 15-road later sets them in two columns.
  - No score, no grade, as question 18 decided.
- **Re-reading a crossed threshold.** Each History page gains a plain ticket *Read it again*
  under its entry. It opens that threshold's episode in the same step spreads the live telling
  uses (`#past-<k>-step-<n>`, `#past-<k>-told`, `k` counting crossings from 1), with *Read on*
  between steps exactly as live, and the told spread's foot reading *Back to History* (to the
  History spread holding that crossing) in place of *The road goes on*. The re-reading is told
  whole at once: no wait, no streaming, never the wait page. It opens at a night, during a telling
  (the live telling goes on; the Challenge tab still leads back to it) and at the run end. A
  re-read spread changes nothing and offers nothing to change. It sits under the History tab,
  turns forward from History and back to it, and in step order within itself; its pages carry the
  folio of the History spread it came from. While it loads (one short request) its pages show a
  plain placard *The pages are turning…*; if it fails, the server's words.
- **The wait before the first beat** (question 17; firm at most ~15 s, about 9 s today) is step
  1's spread before step 1 opens. Left page: the challenge's name, its opening on a placard with
  the drop cap (fixed content, as on the Challenge page), the rite and customs committed as small
  ribbons, and the line *The crew step up…*. Right page: the challenge plate on its stage as
  today, with the members sent forward standing as cut-outs at the stage's lip, each captioned
  with name and stance. Nothing moves: the style kit allows no animation but the page turn. Once
  step 1 opens, the spread becomes step 1 as today. After a retold telling the wait shows again,
  with *The teller loses the thread, and begins again.* above the line. **After a reload during
  the wait**, the page shows the opening, the plate and the line but not the crew or ribbons: the
  loadout sent is held only by the open page, as it is today (see the decisions).
- **Begin a new run over an open one** (question 20). History's newest spread carries a plain
  ticket *Begin a new run* at the right page's foot (on the empty History too) whenever the run is
  open: at a night, a night after an untold threshold included. While a threshold is told it shows
  `aria-disabled`, and the server refuses too. It opens a two-choice picker titled *End this
  run?*: *Keep walking this road* (focused first) and *End it and choose a new crew*. Choosing the
  second ends the open run on the server and opens the crew pick. A run ended this way shows no
  run end spread: the player asked to leave it. Closing the browser still keeps the run.

**On the server.**

- **`GET /api/runs/{id}/history/{index}`** returns one crossed threshold's re-reading, `index`
  being its place in the run's history from 0 (the client's `k` is `index + 1`; crossings are
  told in road order, so it is also the threshold's position). The path takes a non-negative
  integer, so `-1` is a 404 rather than the last crossing. It returns `PastView`: `challenge`, the
  full `ChallengeView` already sent for the threshold ahead (all fixed content of a threshold
  already crossed, so ADR-0021 holds); `parts`, a list of `{ name, data }` in the client's
  `TellingEvent` shape, from `parts_of(record.episode, consequences)` through `part_event`, the
  consequences rebuilt from the record's `RecordedConsequence`s and the content (a consequence id
  the content no longer has becomes no card, as `_history` already tolerates); and `told`, an
  `AftermathView` (epilogue, picture, debrief, reveal). `told_event` is rebuilt on the same
  `aftermath_view(record, state, content)`, as `AftermathView` plus `run`. 404 for an unknown run,
  an index not crossed, or a crossing whose challenge the content no longer has. Readable on an
  ended run and mid-telling. The judgement's private fields (summary, reason, fired liabilities)
  never travel, only `deciding` inside the reveal, as today.
- **`POST /api/runs/{id}/end`** ends an open run: `RunEnd(reason="left", at=position)`, saved, its
  spend logged, and its view returned. 409 while its threshold is being told (`Tellings._carry`
  saves the state it started from when the telling ends, so ending a run mid-telling would be
  undone; refusing is the simple guard), 409 when it has already ended, 404 for an unknown run.
  `POST /api/runs` keeps its 409 while a run is open: the client ends the run, then begins, two
  calls, so a stray begin never ends a run. `RunEnd.reason` gains `"left"`, a word the player
  never sees; the harness's report counts it with the other two ends.
- **The run's spend in the log.** The per-threshold line gains the run's total so far, and a run
  that ends (arrived, too few walk, or left) logs one line, written by one helper both paths call:
  *Run <id> ended (<reason>) after <n> threshold(s): <calls> call(s), $<dollars>, <unreported>
  unreported*. Unreported calls make the dollars a lower bound, as the per-threshold line says.
- **A spend cap per run, before the first live run.** The owner's decision ("Arbiter model": "a
  hard spend cap before any paid test run") covers the first live run. A new setting,
  `RUN_SPEND_CAP_USD` (default `0.10`, about eleven times the projected cost of an 8-threshold
  run), makes Set out answer 409 *This run has spent its allowance.* once the run's recorded spend
  has reached it; the client shows it like any refusal, on the torn slip. A threshold already being
  told finishes, so a run overshoots by at most one threshold's attempts (three tellings at most,
  about half a cent). The cap reaches the routes as a dependency beside the seed, which tests and
  the harness override, so the daily spend cut-off later attaches at the same place. It goes into
  `settings.py`, `server/env.example` and `render.yaml` together, as the blueprint test demands.

**A whole road in the server's tests.** One scripted test plays a whole road through the API on
the rehearsal arbiter, with the fixed seed: each night it sets out the first three walking members
in the first stance, follows the telling, and checks that the re-reading of that threshold equals
what was streamed after the telling's last `retold` (the same parts, and the same aftermath and
reveal as the `told` event without its run). It goes on until the run ends, then checks the end
view, that every crossed index reads and the next is a 404, and the end-of-run spend line. The
harness's bots already play many roads; this one is in the server's own suite, so a change that
breaks a whole road fails `pytest server/tests`.

**The owner's first live run** is the milestone's last step and the owner's, on his machine with
`ARBITER=live` (the key never reaches a session). `.context/development.md` gains a short "A live
run" section: what to set, what one run should cost (about one cent for eight thresholds), the cap,
and the log line to read at the end.

### Decisions this plan takes

- **The run end is routed inside the book**, not a page beside it. Alternative: keep
  `RunEndPage` outside the book and add a History list to it (rejected: History, re-reading and
  the page turn are the book's, and re-reading from the end needs the History tab).
- **The book's data is an open run or an ended one, never an ended run passed off as open.**
  `BookData.run` becomes `OpenRun | EndedRun` (`EndedRun = RunView & { phase: 'ended'; end:
  EndView }`); `resolve` lets an ended run open only `history`, `past` and `end`, and `spreadPages`
  narrows once at its top, so the Camp, Challenge, crew and live episode spreads keep reading
  `run.next` and `run.night` without null checks. Alternative: let `isBook` accept an ended run
  and add null checks to the spreads (rejected: every spread would carry a case it can never meet).
- **Re-reading reuses the live step and told spreads**, given where *Read on* and the told foot
  lead. The episode pages already take an `Episode` (`{ challenge, playback }`, built in milestone
  3 for this); `Episode` gains `links` (where step `n` and told are, and the told foot: *The road
  goes on*, *Set out again* or *Back to History*) and `committed` (the loadout sent, or null for a
  re-reading and after a reload). The wait is its own pair of pages, `WaitLeft` and `WaitRight`,
  which step 1's pages return while step 1 has not opened, so `StepLeft`'s branches do not grow.
  Alternative: separate re-reading components (rejected: two copies of the book's most detailed
  spreads).
- **The playback keeps the aftermath apart from the run after it.** `Playback.told` becomes an
  `Aftermath` and the live run after the telling moves to `Playback.after`, which `goOn` reads, so
  a re-reading's playback has a `told` and no run. `fromParts(parts, aftermath)` folds the stored
  events through the live `playback()` reducer and ends with that aftermath. No second reducer.
- **The wait reads the loadout the client sent, not a server copy.** Alternative: `RunView`
  carries the set-out being told, kept by `Tellings` (rejected after review: a new view, a stored
  value in the telling registry and a signature change on every run view, to cover a reload inside
  a nine-second window; after a reload the wait shows its fixed parts).
- **Re-read pages are components that share one fetch.** `PastLeft` and `PastRight` (in
  `history/`) each call `usePast(runId, crossing)`, which reads a module-level cache keyed by run
  and crossing, so both pages and the page turn's leaf copies share one request; a stored episode
  never changes, so it is kept for the session. `spreadPages` stays a plain function that returns
  these components. Alternative: fetch in `useRun` and hold every re-reading in the book's data
  (rejected: the book's data would grow a cache of past episodes it otherwise never needs).
- **One rule for which History spread holds a crossing**, `historyPageOf(crossing,
  historyLength)` in `history/pages.ts` beside `historyPages`, used by `route.ts` (resolve, rank,
  folio) and by the *Back to History* link; `route.ts`'s own count of History spreads moves onto
  the same module. `rank` takes the history length.
- **Re-read routes get their own token** (`past-<k>-…`): `history-<n>` already counts spreads,
  not crossings, and its pattern would swallow a compound hash.
- **Begin a new run is its own small component** (`history/BeginAnew.tsx`: the ticket and its
  confirming picker), so the History pages stay a display of the past.
- **The cap refuses Set out, not a call mid-telling**: stopping a telling halfway would leave a
  threshold half told, and the overshoot is bounded at one threshold.

### Debt named

`App.tsx` decides between the crew pick and the book, and holds the game's navigations and the
live step's bookkeeping (`lastStep`, the restart effect), which assume every episode route is the
live telling's. Routing the run end into the book removes one branch; re-read routes are kept out
of the live bookkeeping by their own kind (`past`), not by checks in `App`. No further split.

## Changes

Paths are under `client/src/` unless they start with `server/`, `harness/`, `render.yaml`,
`.context/` or `.claude/`; `NR` is `server/src/narrative_rogue`.

### Server

| File | Change |
|------|--------|
| `NR/run/state.py` | `RunEnd.reason` gains `"left"`; its docstring names the three ends. |
| `NR/run/aftermath.py` | New `leave(state) -> RunState`: the run ended as `left` at its position; raises `ValueError` for an ended run. |
| `NR/settings.py`, `server/env.example`, `render.yaml` | `run_spend_cap_usd: float` from `RUN_SPEND_CAP_USD`, default `0.10`; a value that is not a positive number raises `ValueError`, as `_arbiter` does. |
| `NR/api/views.py` | `EndView.reason` gains `"left"`. New `AftermathView` and `aftermath_view(record, state, content)`; `ToldView` is `AftermathView` plus `run`, and `told_event` is built on it. New `PastView` (`challenge: ChallengeView`, `parts`, `told: AftermathView`) and `past_view(state, index, content) -> PastView \| None` (None past the crossings or when the challenge is gone). |
| `NR/api/tellings.py` | The per-threshold log line adds the run's total. New module function `log_run_end(state)`, called by `_carry` when the saved run has ended and by the end route. |
| `NR/api/runs.py` | `GET /runs/{id}/history/{index}`; `POST /runs/{id}/end`; new dependency `get_spend_cap()` beside `get_seed`, read by Set out, which refuses with 409 at the cap. |
| `harness/roads.py` | The report counts `left` with the other ends; the app's overrides pin the cap. |

### Client: data and routes

| File | Change |
|------|--------|
| `api/types.ts` | `EndView.reason` gains `'left'`; new `Aftermath`, `ToldEvent = Aftermath & { run }`, `PastView`. |
| `api/client.ts` | `getPast(runId, index)`, `endRun(runId)`. |
| `api/useRun.ts` | `BookData.run: OpenRun \| EndedRun`, with `isOpen` and `isEnded` guards in place of `isBook`; new action `beginAnew()`: end the open run, then show the crew pick (a refusal shows as today); `beginAgain` stays for the run end's *Set out again*; `goOn` reads `playback.after`. |
| `episode/playback.ts` | `Playback.told: Aftermath \| null`, new `Playback.after: RunView \| null` (set by `told` and `untold`); new `fromParts(parts, aftermath)`. |
| `history/pages.ts` | New `historyPageOf(crossing, historyLength)` and `historySpreadCount(historyLength)`, which `route.ts` now uses. |
| `history/usePast.ts` (new) | `usePast(runId, crossing)`: the re-reading as `{ episode } \| { loading } \| { failure }`, fetched once per run and crossing into a module-level cache. *Responsibility:* past episodes as the client holds them. *Exports:* `usePast`. |
| `book/route.ts` | Route kinds `end` and `past` (`{ kind: 'past'; crossing; part: EpisodeRoute }`); `parseHash`/`toHash` for `#end`, `#past-<k>-step-<n>`, `#past-<k>-told` with their own pattern; `resolve` opens one guard at its top for an ended run (everything but `history`, `past` and `end` opens `#end`), sends `#end` before the end to Camp and `past` beyond the crossings to History; `tabOf` (`past` → history, `end` → end); `rank(route, crew, historyLength)` puts a re-reading just after its History spread, steps in order, and `end` last; `folio` gives a re-reading its History spread's folio; `Tab` gains `'end'`; `drawn` leaves `past` alone (a re-reading is told whole). |
| `App.tsx` | Renders the crew pick or the book; the run end is a spread inside it; the last *The road goes on* of a run that ended opens `#end`. `lastStep` and the restart effect see only live episode routes. Header comment updated. |

### Client: spreads

| File | Change |
|------|--------|
| `episode/EpisodeSpreads.tsx` | `Episode` gains `links` and `committed`; the step and told pages take their hashes and told foot from `links`. New `WaitLeft` and `WaitRight` (the wait as above), returned by step 1's pages while step 1 has not opened and the playback is not untold. |
| `history/PastSpread.tsx` (new) | `PastLeft` and `PastRight`: `usePast`, then the placard while loading, the server's words on failure, or the episode pages with the re-reading's links. *Responsibility:* drawing a crossed threshold's episode again. *Exports:* `PastLeft`, `PastRight`. |
| `book/Spreads.tsx` | Narrows the run once; switches `end` to the end spread and `past` to `PastLeft`/`PastRight`; builds the live `Episode` (with the form as `committed`) only for live step and told routes. |
| `book/Tabs.tsx` | At an ended run: *History* and *The End*. |
| `end/EndSpread.tsx` (new, replaces `RunEndPage.tsx`) | `EndLeft` and `EndRight`, the run end spread as above. *Responsibility:* the run's end. *Exports:* `EndLeft`, `EndRight`. |
| `history/HistorySpread.tsx` | *Read it again* under each entry; `BeginAnew` at the newest spread's right foot while the run is open. The run end's compact list goes, with the comments naming it. |
| `history/BeginAnew.tsx` (new) | The *Begin a new run* ticket and its two-choice picker (`usePicker`). *Exports:* `BeginAnew`. |
| `book/book.css` | The end spread's roll and road lines, the wait's figures at the lip, *Read it again*; compact sizes for 844x390. |

### Docs

| File | Change |
|------|--------|
| `.claude/skills/narrative-rogue-style/SKILL.md` | The run end spread, the wait, re-reading and the confirming picker under "Components"; "Where things live" names `end/EndSpread.tsx`. |
| `.context/development.md` | "A live run" (above). "Playing locally": "One run is open at a time: a new one starts once the open one has ended" becomes "One run is open at a time; *Begin a new run* on the History tab ends it first, after asking"; the in-process overrides gain `get_spend_cap`; the route list gains `#end`, `#past-<k>-step-<n>` and `#past-<k>-told`, and "The crew pick and the run end have no route" becomes "The crew pick has no route"; the phone check's "no block but a step's beats and the run end's road may scroll" loses "and the run end's road". |
| `.context/deployment.md` | `RUN_SPEND_CAP_USD` among the settings Render reads. |

## Tests

Server (pytest, the `Api` fixture and SSE parser in `server/tests/test_api_runs.py`, its overrides
gaining the cap):

- A whole road on the rehearsal arbiter, scripted as above, to its end: each threshold's re-reading
  equals its streamed parts after the last `retold`, and its aftermath equals the `told` event
  without `run`; the end view's reason and `at` agree with the history; every crossed index reads,
  the next is 404; the run-end spend line is logged once (a loguru sink).
- `GET /history/{index}`: 404 for an unknown run, an index not crossed and `-1`; readable on an
  ended run and while a telling runs; a consequence id the content no longer has gives a step end
  with no consequence; `test_no_view_or_event_shows_what_a_threshold_not_yet_crossed_hides`
  extended to the new route.
- `POST /end`: ends an open run as `left`, logs its spend line, and `POST /runs` then succeeds;
  409 while told, 409 when ended, 404 unknown.
- The spend cap: Set out refused with 409 once the stored run's spend has reached the cap (a
  prepared state), accepted below it; the setting refuses zero, a negative and a non-number
  (`test_settings.py`).
- `leave`: ends an open run at its position, refuses an ended one (`test_run_aftermath.py`).

Client (vitest, pure functions, as today):

- `episode/playback.test.ts`: `fromParts` gives a `told` playback with the steps, beats and
  consequences of its parts, equal to the live reducer fed the same events, with no `after`; a
  live `told` sets both `told` and `after`.
- `history/pages.test.ts`: `historyPageOf` for the newest, an odd last and the oldest crossing.
- `book/route.test.ts`: round-trips for `end` and `past`; bad `past` hashes (`#past-0-told`,
  `#past-1`, `#past-1-step-4`) give null; at an ended run `resolve` sends Camp, Challenge, steps
  and crew to `#end` and keeps History and `past`; `#end` before the end opens Camp; `past` beyond
  the crossings opens History; `rank` puts a re-reading after its History spread and before the
  next newer one, and `end` last.

Accepted gap: `usePast`'s cache and `beginAnew`'s end-then-pick order are hook code, which the
client does not test (no component or DOM tests, as before); the checks by eye cover them.

No tests for the stylesheet, the spreads' markup or the copy.

## Checks by eye

With the rehearsal arbiter, a Playwright script in the scratchpad walks a run to its end at
844x390 and 1440x900: the wait (and after a reload during it), a re-reading from History mid-run,
during a telling and from the run end, *Begin a new run* through its picker by keyboard, and the
run end spread for both ends (the too-few end from a prepared run file). Nothing may spill off its
page and no block but a step's beats may scroll; no text under 13px. Screenshots go to the
project's shared folder for the owner.

## Out of Scope

- The owner's live run itself (his machine, his key); this milestone prepares it and the log line.
- The daily run quota, the bot check and the daily spend cut-off (they process personal data and
  need their own settlement first).
- Porting the readings, the run end and the wait into the style kit's prototype (`wings.html`).
- New art, new content, any change to the arbiter's prompt or the night's rules.
- The copy proofreading pass with Haiku runs suggested after milestone 3.
