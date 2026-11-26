---
status: implemented
type: feature
complexity: complex
---

# First playable, milestone 2: the night watch and what the crew know

Milestone 2 of `.plans/completed/2026-11-25_first-playable.md` (confirmed by the owner on
2026-11-25). The product behaviour comes from that plan's "Questions for the owner", every
recommended answer of which the owner confirmed: 3 (exchange), 5, 6, 7, 8, 9, 13, 14, 18, 19 and
21. This plan reopens none of them. It names the state, rules, views, routes and tests the
milestone sketch asked for.

Approved by Odin on 2026-11-26 ("Approve and build"), including the four decisions this plan
adds beyond the confirmed answers: Tend pays from the spares only; a waiving good word lapses at
Set out; a consequence's free scout is applied as the night opens; runs saved under M1 no
longer load. The plan was not separately reviewed before implementation.

Archived on 2026-11-26. Settled after the build:

- **Set out ends the night** (confirmed answer 21), found by code review: after an untold
  threshold the night keeps its jobs, clue and face-up parts but takes no more jobs or asks;
  exchange stays free.
- **A good word's waiver lasts one night, and the content says so** (Odin, 2026-11-26, choosing
  "One night, reword content"). The seven `tend-waived` consequence names said "the next
  settlement asks no item for Tend"; they now say "the next camp". The judge reads these names,
  so encounters with them differ slightly from what the bake-off measured.

## Problem

A run goes straight from one threshold to the next. There is no night: no job slots, no Scout,
no Tend, no exchanging items, no asking what a member remembers. The consequences that should
land in the night (a free scouted part, a job more or fewer, Tend's item waived) are recorded
and then ignored. The arbiter only ever hears rumours, and the client has no Camp, no History
list and only a one-line run end. Without the night, the game's run cycle ("camp actions, then
set up the loadout, then watch the encounter") is missing its first step, and so is the
attrition the night watch is there to create.

## Approach

### What stays as it is

- **The arbiter's prompt, schema and checks do not change**, so the bake-off stays valid.
  `Beliefs` (`arbiter/setup.py:79-84`) already carries clue ids, rumour ids and scouted slots.
  `assemble_encounter` already turns them into `Belief`s with their truth from the roll
  (`arbiter/encounter.py:439-476`, ADR-0004), and `prompt._beliefs` (`prompt.py:124-137`)
  already words all three ("A clue about …", "A rumour about …", "Scouted, …"). The eval cases
  have always sent them. M2 only fills them in `run/threshold.py`:
  `Beliefs(clues=<heard clue ids>, rumours=threshold.rumours, scouted=night.face_up)`. A Spent
  member already comes from `RosterEntry.weary` (`encounter.py:402-418`), which the run now
  takes from the night's jobs.
- **Kept out of the parallel thread's files:** `run/telling.py`, `arbiter/live_episode.py`,
  `client/src/episode/EpisodePages.tsx` and `api/stand_ins.py` are untouched. So is
  `api/tellings.py`: the night reaches the telling through the `RunState` it already passes to
  `apply_resolution`. `client/src/App.tsx` is touched by this plan. If the parallel thread
  also edits it (for example to change how `onGoOn` reloads the run), the second one to land
  merges by hand.

### The consequence-effect refactor: only the run-side part, folded in

The M1 plan wanted a dedicated "one place per effect" refactor before M2, because the night
would be "the second run-side reader of the scout, job and Tend effects". **M2 removes that
second reader by construction instead.** `run/aftermath.py`'s exhaustive `match` over `Effect`
becomes the one place in the run where every effect lands. That includes `scout`,
`camp-job-gained`, `camp-job-lost` and `tend-waived`, which now open the next `Night`:

- the net job change;
- the number of Tend waivers;
- the parts a free scout turns face-up.

The night's rules (`run/night.py`) read that `Night` and never read an effect or a record. A
new effect still fails the type check in exactly one run-side place.

The arbiter-side spread (`Encounter.targets_for`, the prompt's `_falls_on`, `PickStanding`,
`inventory.items_gone`) stays as it is. M2 adds no in-encounter reader, so nothing in M2 strains
that seam. Reaching `_falls_on` would change the prompt and void the bake-off, and that seam is
the backlog item's real remaining content.

Alternatives considered:

- **Run the whole refactor first.** It risks the prompt for a seam M2 does not touch.
- **Let `night.py` read the last record's consequences, as the M1 sketch said.** That is the
  second reader the debt warned about. It also scatters effect names across two run modules.

This replaces the M1 sketch's "the night reads the last record's consequences; nothing is
stored twice". The record still keeps what stood. The night holds what it did to the next
night, which is application, not a copy. ADR-0023 records this at implementation (next free
id; a parallel thread may take it first, so the implementer checks).

The -pm backlog item "Each consequence effect is handled in one place" should be rewritten down
to the arbiter-side part once this lands. That is outside this repository; the summary names it.

### The state the night adds (`run/state.py`)

- **`Night`**, one per threshold ahead, held as `RunState.night` (default `Night()`, so
  `new_run` opens the first night with nothing carried, per question 5). Its fields:
  - `job_change: int` (the net carried from the last threshold's consequences);
  - `waivers: int` (Tend items waived by a good word);
  - `face_up: tuple[SlotName, ...]` (parts turned face-up, in the order turned);
  - `jobs: tuple[Job, ...]`;
  - `clues: tuple[HeardClue, ...]` (`HeardClue(member, clue)`).

  Properties: `workers` (the members on a job tonight) and `asked` (the member asked, or None:
  one ask per night, and an ask always yields a clue or is refused).
- **`Job`** = `ScoutJob(kind="scout", member, part: SlotName)` |
  `TendJob(kind="tend", member, patient, wound, item: Id | None)`, discriminated on `kind`. A
  waived Tend has `item=None`. Waivers left = `waivers` minus the waived Tends, so nothing is
  counted twice.
- **`CrewState.weary` goes.** Weary is derived: a member is weary at the threshold when they
  work a job in `state.night` ("who is weary from which job" is then one fact). The M1 rule
  "weary cleared for everyone" becomes implicit, because the next `Night` has no jobs.
- **`ThresholdRecord.night: Night`**. At the aftermath, the night before a threshold moves into
  its record, and a fresh one opens. This gives "parts face-up per threshold" and "clues heard"
  for every crossed threshold. It also gives the History list its downtime actions
  (`concept/decisions.md`, "Book structure": History holds "past encounters and downtime
  actions"), without storing anything twice.
- **Runs saved under M1 no longer load.** They carry `weary` and lack `night`, and models are
  `extra="forbid"`. `latest_open` already skips such a file with a warning, and the client then
  offers a new run. There are no players and only local development files, so a migration is
  not worth its code. `.context/development.md` says to delete `server/runs/`.

### The night's rules (`run/night.py`, new)

Each action is a pure function returning the next `RunState`, or raising
`NightRefused(problems)` with every problem found, the way `run/threshold.py` raises
`LoadoutRefused`. Every action is refused once the run has ended. Per question 21, a job takes
effect when assigned and cannot be undone, and Set out ends the night.

- **Slots** (questions 7 and 13): `job_slots(state)` = `JOBS_AT_SETTLEMENT = 3` when the camp
  is a settlement, else `JOBS_AT_CAMP = 2`, plus `night.job_change`, never below
  `MIN_JOBS = 1`. `is_settlement(position)` is true for `position > 0` and
  `position % SETTLEMENT_EVERY == 0` (`SETTLEMENT_EVERY = 3`). The camp before threshold index
  3 follows the third threshold, which gives settlements after thresholds 3 and 6 on the 8-road
  and 3, 6, 9 and 12 on a 15-road. There is no camp after the last threshold, because the run
  has ended by then. No holy places.
- **`assign_job(state, content, job)`**. Refused when:
  - the worker is not a walking crew member, or already works a job tonight;
  - no slot is left.

  **Scout** (question 8): the player chooses the part, which must be face-down. The worker must
  not be wounded (holding an unscarred wound card). The part's slot is appended to
  `night.face_up`.

  **Tend**: the `patient` must be walking and hold `wound` unscarred. A wounded worker may only
  tend themselves. The item:
  - with a waiver left, `item` must be None, and the waiver is used;
  - otherwise `item` must be one of the spares, and one copy leaves the spares.

  The wound card leaves the patient's wounds and its `scar.id` joins their scars.

  **Tend pays from the spares only.** Exchange is free, so the player moves a held item to the
  spares first. That reaches the same outcomes with one place to pay from, instead of a second
  "which hand" rule.
- **`ask(state, content, member)`** (question 9). Refused when:
  - the member does not walk;
  - someone was already asked tonight;
  - every part of the next threshold is face-up.

  Otherwise, a face-down part is drawn with `rng_for(seed, position, "ask")`, then one clue of
  that part's rolled variant. Drawing the part first means a variant with two clues is not
  favoured. The clue is appended as `HeardClue(member, clue)`. Free: no slot, and the member
  does not become weary.
- **`exchange(state, member, item: Id | None)`** (questions 3 and 6, free). After the exchange,
  `member` (walking) holds `item`:
  - an item from the spares: one copy leaves the spares, and the member's old item, if any,
    joins them;
  - an item another walking member holds: the two swap;
  - None: the member's item goes to the spares.

  Refused when the item is neither among the spares nor in a walking member's hand, or when the
  member already holds it. When an id is both spare and held, the spare is taken.

`run/night.py`'s responsibility is the night's rules. It imports `rng_for` from `run/roll.py`,
and `run/roll.py` does not import it back: the first night is `Night()` by default, so there is
no import cycle.

### Consequences landing in the night (`run/aftermath.py`)

`apply_resolution`'s `match` now gathers:

- `camp-job-gained` → +1 job;
- `camp-job-lost` → −1 job;
- `tend-waived` → +1 waiver;
- `scout` → +1 free scout.

After the crew and record are built, it opens the next `Night(job_change=…, waivers=…,
face_up=…)`. The free scouts' parts are drawn without repeats from `SLOT_NAMES` with
`rng_for(seed, next_position, "free-scout")`, at most three (question 14: a random face-down
part, and at the night's opening all are face-down). Per question 13, a carried job change
holds for the next night only. A waiver lapses in the same way: unused at Set out, it is gone.
The record gets `night=state.night`. `record_spend` (an untold threshold) leaves the night as
it is, so its jobs, clue and face-up parts stand for the next Set out (question 16's "the
loadout stays as set").

### Into the encounter (`run/threshold.py`)

- The roster's `weary` is `member in state.night.workers`.
- `Beliefs` is filled as above.
- `_belief_problems` already refuses a clue not of this challenge, so the arbiter's check
  stays the backstop.

### What the client may see (ADR-0021, `api/views.py`)

A face-up part and a heard clue are now known and are sent. Nothing else of a threshold not
yet crossed is.

- **`ThresholdView` gains:**
  - `face_up`: slot, label and the rolled variant's `facts`. Never its `why`, never its id.
  - `face_down`: slot and label only. The label is "What it asks", "What it forbids", or the
    challenge's third-slot name, which is part of the fixed core.
  - `clues`: the clue's wording and who told it. Never the clue's id (ids name variants), and
    never which part it speaks to (question 9).
- **`RunView.night: NightView | None`** (None once ended):
  - `settlement`;
  - `slots` and `jobs_left`;
  - `job_change` (so the page can say "one job more, carried from the road");
  - `waivers_left`;
  - `asked`;
  - `jobs` as `JobView(kind, member, part, patient, item)`.
- **Status:** `weary` comes from the night's jobs.
- **`HistoryView` gains** the night before its threshold: its jobs and the clue heard, from
  `record.night`.

One helper, `_slot_label(slot, challenge)`, serves the reveal, `face_up` and `face_down`. Today
that labelling is inline in `_reveal`.

### Routes (`api/runs.py`)

- `POST /api/runs/{id}/night/job` (body: the `Job` union);
- `POST /api/runs/{id}/night/ask` (body: `{member}`);
- `POST /api/runs/{id}/night/exchange` (body: `{member, item}`).

Each answers 200 with the `RunView`, 422 with the problems on `NightRefused`, 409 when the run
has ended or a telling is running, and 404 for a malformed or unknown id. All three go through
one private helper: load, the two 409 checks, the action, save, view. `Ask` and `Exchange` are
request models beside `NewRun`. The 409 check, the action and the save are synchronous, so on
the one event loop no Set out can start between them.

### The client, plain pages (milestone 3 dresses them)

- **Tabs:** three plain buttons, History, Challenge and Camp (`book/Tabs.tsx`), held in `App`
  state. No hash routes; milestone 3 adds them. Each new night opens on Camp (the run opens at a
  night, question 5, and the cycle starts with camp). Challenge and History are one click away.
- **Camp spread** (`camp/CampPage.tsx`).
  - Left: the crew with their status, held item, wounds and scars, and per walking member an
    exchange control (`camp/ExchangeControl.tsx`: hold a spare, swap with a member, or put the
    item down).
  - Right: "Wild camp" or "Settlement", jobs left of slots, the carried change and waivers in
    plain words, the jobs assigned (who, and what they did), a Scout form and a Tend form
    (`camp/JobForms.tsx`), and "Free tonight: ask what they remember". The style skill's watch
    picker rules hold in plain form: members on watch are disabled, and the wounded are offered
    only for Tend, of themselves.
- **Challenge spread.**
  - Left page (`ChallengePage`) gains "What the crew know": rumours, clues as "<Name> remembers:
    “…”", face-up parts as "<label>: <facts>", and the face-down parts by label, with "Learn
    more" being the same `ScoutForm` (the style skill: Learn more and the camp job "read the
    same watch state").
  - Right page (`LoadoutPage`) marks weary members ("worked tonight; arrives Spent") and offers
    the same `ExchangeControl` below the loadout (question 3: exchange at the night and on the
    Challenge page).
  - After an exchange, the loadout form drops `carriesItem` for a member whose hand emptied
    (`reconcile` in `challenge/loadout.ts`).
- **History** (`history/HistoryList.tsx`): one entry per crossed threshold, with gained, lost,
  spent and stayed behind, and the night before it (jobs, clue heard).
- **Run end** (`end/RunEndPage.tsx`, replacing App's inline end; questions 18 and 19):
  - which end it was ("The caravan reaches the city before the gates close." or "Too few can
    walk on. The road ends at <threshold>.");
  - the crew who still walk;
  - each one who stayed behind as "<Name> stayed behind at <threshold>";
  - the road, as the `HistoryList`;
  - no score; then "Set out again", which opens the crew pick as M1's button does.
- **Pure rules for the forms** (`camp/night.ts`): who may work which job, the patients a worker
  may tend, whether asking is open, and what a member may take in an exchange. The server stays
  the authority.

### The harness

The bots see only the run view, so the night is new information and new requests.

- `bot.night(player, run, catalogue, rng)` returns the night's requests in order. All styles
  ask one walking member when a part is face-down.
  - `bold` scouts face-down parts with members not wounded while slots are left, tends a
    wounded member when a spare or a waiver allows, and moves spares into empty hands.
  - `cautious` tends first and scouts only with members it will not send (all but the
    freshest).
  - `random` does any of these by chance.

  The night is played only before the first Set out of a threshold, not again after an untold.
  An empty night is legal, so a bot that does nothing still finishes.
- `roads.py` posts each request and tallies it:
  - 200 counts per kind;
  - a 422's problems go into `refused`;
  - any other answer is a violation.

  It also checks what a player would see as broken:
  - a 200 Scout whose part is not in `next.face_up`;
  - a 200 ask with no new clue;
  - `jobs_left` below zero;
  - a weary member who worked no job.

  The report and summary gain a night line (jobs, asks, exchanges, refused).

### Build order, test-first

1. State, `run/night.py`, the aftermath and the threshold, with their tests (server only).
2. Views and routes, with the API tests and the extended leak test.
3. The client pages and `camp/night.ts`.
4. The harness, ending with a rehearsal simulation of 20 roads with no violations:
   `python -B harness/simulate.py --out <empty folder outside the repo>`.
5. Docs and ADR-0023.

Rehearsal arbiter only, no paid calls.

## Changes

Paths under `server/src/narrative_rogue/` unless they start with `server/`, `client/`,
`harness/`, `.context/` or name a root file.

| File | Change |
|------|--------|
| `run/state.py` | New `Night`, `ScoutJob`, `TendJob`, `Job`, `HeardClue`; `RunState.night: Night = Night()`; `ThresholdRecord.night: Night`; `CrewState.weary` removed (weary derives from `Night.workers`). Docstrings name the night. |
| `run/night.py` (new) | The night's rules as above: `job_slots`, `is_settlement`, `assign_job`, `ask`, `exchange`, `NightRefused`, and the constants. |
| | *Responsibility:* the night's rules: slots, jobs, asking, exchange, each a pure function to the next state or a refusal. *Exports:* `NightRefused`, `assign_job`, `ask`, `exchange`, `job_slots` (plus the constants `JOBS_AT_CAMP`, `JOBS_AT_SETTLEMENT`, `SETTLEMENT_EVERY`, `MIN_JOBS`). |
| `run/aftermath.py` | `apply_resolution`'s existing `match`: the four night effects now gather a job change, waivers and free scouts instead of passing. New private `_next_night(after, carried)` opens the `Night`, drawing free-scout parts from the seed. The record takes `night=state.night`; the `weary: False` reset goes. The module docstring says every effect lands on the run here, the night's included. |
| `run/threshold.py` | `_unhooked`: roster `weary` from `state.night.workers`; `Beliefs` with the heard clue ids and `night.face_up` beside the rumours. Docstring updated. |
| `run/__init__.py` | The docstring names the night. |
| `content/models.py` | The `EFFECTS` comment (lines 133-137): `apply_resolution` is the run's one place for every effect, the night's included. |
| `api/views.py` | `ThresholdView` gains `face_up`, `face_down` and `clues` (new `FaceUpView`, `PartView`, `ClueView`), built by `_threshold` from the night. `RunView.night: NightView \| None` (new `NightView`, `JobView`). `_status` takes the night. `HistoryView` gains `jobs` and `clues` from `record.night`. New `_slot_label`, which `_reveal` uses too. The module docstring's "all are face-down in the first playable" becomes what is face-up now. |
| `api/runs.py` | Three routes, `night/job`, `night/ask`, `night/exchange`, through one private `_night_action` helper; `Ask` and `Exchange` request models; the module docstring lists them. |
| `client/src/api/types.ts` | `Night`, `Job`, `FaceUp`, `Part`, `HeardClue`; `ThresholdView` and `HistoryEntry` fields; `RunView.night`; `JobRequest`, `AskRequest`, `ExchangeRequest`. |
| `client/src/api/client.ts` | `assignJob`, `askMember`, `exchangeItem`, each returning the `RunView` and throwing `Refused` on 409 or 422 (the existing `call`). |
| `client/src/camp/night.ts` (new) | Pure rules for the night's forms. |
| | *Responsibility:* what the night's forms may offer, mirroring the server's rules. *Exports:* `workersFor`, `patientsFor`, `canAsk`, `exchangeOptions`. |
| `client/src/camp/CampPage.tsx` (new) | The Camp spread's two pages, plain. |
| `client/src/camp/JobForms.tsx` (new) | `ScoutForm` (also Learn more on the Challenge page) and `TendForm`. |
| `client/src/camp/ExchangeControl.tsx` (new) | One member's exchange choice, used on Camp and on the Challenge page. |
| `client/src/history/HistoryList.tsx` (new) | The plain History list, also the road on the run end page. |
| `client/src/end/RunEndPage.tsx` (new) | The plain run end (questions 18 and 19). |
| `client/src/book/Tabs.tsx` (new) | Three plain tab buttons. |
| `client/src/challenge/ChallengePage.tsx` | "What the crew know": clues, face-up parts, face-down parts, and Learn more (`ScoutForm`); takes the catalogue, the run and an `onJob` callback. |
| `client/src/challenge/LoadoutPage.tsx` | Marks weary members; `ExchangeControl` below the loadout. |
| `client/src/challenge/loadout.ts` | New `reconcile(form, crew)`: drops `carriesItem` for a member whose hand is empty. |
| `client/src/App.tsx` | A tab per night (Camp first, keyed by threshold like the loadout form); night actions through the existing `act`; `reconcile` on each new run view; the end goes to `RunEndPage`. |
| `harness/bot.py` | New `night(player, run, catalogue, rng)`; the docstring names it. |
| `harness/roads.py` | `_play_one` plays the night before a threshold's first Set out; new `_night_problems(request, before, after)`; tallies and report and summary lines for the night. |
| `harness/README.md` | The bots now play the night; what the night line reports. |
| `CLAUDE.md` | The `run/` package line names the night. |
| `.context/development.md` | "Playing locally": runs saved before M2 no longer load; delete `server/runs/`. |
| `.context/decisions/0023-…`, `.context/decisions.md` | ADR-0023: every consequence effect lands on the run in the aftermath, and the night reads the night's state, not effects; the arbiter-side handling stays where it is. |

## Tests

Server, pytest, in the existing style (`arbiter_support.py` fixture content, `asyncio_mode =
auto`):

- **`test_run_night.py`** (new):
  - **Slots:** 2 at a wild camp, 3 before index 3 and 6; ±1 from `job_change`; never below 1.
  - **Scout:** turns its part face-up. Refused for a face-up part, a wounded worker, a worker
    already on a job, a lost member, and with no slot left.
  - **Tend:** turns the wound into its scar and takes one copy of a spare when two are held.
    With a waiver, it uses the waiver and takes no item. Refused:
    - with neither item nor waiver;
    - for an item not spare;
    - for an item named while a waiver is left;
    - for a wounded worker tending another;
    - for a patient without that wound.
  - **Ask:** gives a clue of a face-down part's rolled variant, the same for the same seed.
    Refused a second time, when all parts are face-up, and for a lost member. The asked member
    is not weary.
  - **Exchange:** a spare into an empty hand; a spare for a held item (old one to the spares);
    a swap between members; a hand emptied to the spares. Refused for a lost member, an item
    nowhere to be had, and an item already held.
  - **The ended run:** refuses every action.
- **`test_run_aftermath.py`**:
  - The four night effects open the next night: summed job change, waiver count, free scouts
    face-up, distinct, at most three, fixed by the seed.
  - The night before moves into the record, and the new night has no jobs, so nobody is weary.
  - `record_spend` keeps the night.
  - The old weary-reset case is rewritten to this.
- **`test_run_threshold.py`**:
  - Beliefs carry the heard clues, the face-up slots and the rumours.
  - Workers arrive weary in the roster; others do not.
  - An encounter assembled from it has a true `clue` and a `scouted` belief.
- **`test_api_views.py`**:
  - Status weary from the night's jobs (the existing order test rewritten off `CrewState.weary`).
  - `night` is None once ended; `settlement` before index 3; `face_down` excludes `face_up`.
  - History carries the night's jobs.
- **`test_api_runs.py`**:
  - Each night route: 200 with the changed view, 422 with problems, 409 after the end and while
    a telling runs, 404 for a malformed id.
  - **The leak test extended:** after a Scout and an ask, the face-up part's facts and the
    heard clue's wording appear. Its `why`, its id, the other variants' ids, facts and clues,
    and every clue id, do not. A tended wound's card counts as held.

Harness, pytest (`harness/tests/`):

- **`test_bot.py`:** each style's night requests are legal for a sample view; the wounded are
  sent only to tend themselves; no request is made with no slot left.
- **`test_roads.py`:** `_night_problems` flags a Scout whose part is not face-up after, an ask
  with no new clue, and a weary member without a job.

Client, vitest:

- **`camp/night.test.ts`:**
  - workers by job, the wounded only for Tend of themselves;
  - patients for a worker;
  - `canAsk` off once asked or when all parts are face-up;
  - exchange options (spares, other walking members' items, put down).
- **`loadout.test.ts`:** `reconcile` drops a carry whose hand emptied and keeps the rest.

No tests for page copy, the tab buttons, constants or docs.

## Out of Scope

- The arbiter-side half of "each effect in one place" (`targets_for`, `_falls_on`,
  `PickStanding`, `items_gone`): it stays a backlog item, since reaching the prompt voids the
  bake-off.
- Any change to the prompt, the episode schema, the consequence rules or the bake-off.
- Other camp actions, holy places, road forks, recruiting, barter or hearing rumours at a
  settlement (question 6).
- The book's look, hash routes, the page turn and the crew spreads (milestone 3).
- Re-reading past episodes from History, the wait page, and "Begin a new run" over an open run
  (milestone 4).
- Migrating run files saved under M1.
- The parallel thread's fixes in `run/telling.py`, `arbiter/live_episode.py`, `EpisodePages.tsx`
  and the stand-ins.
