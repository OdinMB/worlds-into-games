---
plan-id: resting-places
title: Resting places replace the night; rites and customs become run progression; Spent and the night's consequence effects retire
status: approved
created: 2026-11-28
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: []
decisions:
  - id: ADR-0029
    title: Spent, rest and the night's four consequence effects retire from content, arbiter and run; four effects remain
    status: proposed
    context: With no camp work nothing makes a member weary, and the effects that landed on the night (scout, tend-waived, camp-job-gained, camp-job-lost) lose their home.
    decision: The closed effect table keeps item-gained, item-lost, wound and lost; the arbiter's Spent state, the rest effect and the stale_spent correction are deleted, and each retired entry is rewritten onto a remaining effect.
  - id: ADR-0030
    title: Resting places are fixed content rolled onto the road, with a closed table of action kinds the run applies
    status: proposed
    context: The owner replaces the night with resting places after thresholds 3 and 6, each with its own 4-6 actions, up to 3 taken per visit, some paid with an item.
    decision: A resting_places.yaml list file holds places whose actions each carry one of four kinds (trade, recon, tend, learn); new_run rolls distinct places onto ThresholdRoll.rest; RunState.rest replaces the Night and run/rest.py applies the actions; the run knows its rites and customs and refuses an unlearned one.
  - id: ADR-0031
    title: What the crew know of the road ahead is kept once on the run, per threshold, and projected for every threshold recon reached
    status: proposed
    context: Recon at a resting place must reach thresholds beyond the next, since only two resting places serve eight thresholds.
    decision: RunState keeps face-up parts and heard clues keyed by threshold index and by the action that revealed them; threshold.py reads the entries for its position as Beliefs; views.py sends, for a later threshold, only its core and what recon turned up, extending ADR-0021 and its leak test.
type: feature
complexity: complex
---

# Resting places replace the night

Confirmed by Odin Mühlenbein on 2026-11-28: every decision this plan states. His answers to the
questions at the end, in session: 1 (a) rewrite onto items and wounds; 2 (a) name and picture;
3 (a) rumours stay; 4 (a) shown subdued; 5 (a) open beside the next challenge; 6 (a) pictures
generated after Phase 2 (cap $1.50, owner-approved); 7 (a) a targeted luna-low run capped at $2,
run by the owner on his machine after Phase 1; 8 (a) six places, two per run. Phase 2 waits for
the owner's judge check after Phase 1.

Reviewed on 2026-11-28 by a simplicity reviewer, an architecture and conventions reviewer and one
cold correctness read; their findings are folded in (ADR ids moved past the follow-up batch's
ADR-0028, no import cycle over where rests are placed, one record of what recon revealed, exchange
in its own module, tagged action types, the recon draw's seed key and what counts as hidden,
`tend: all` with nobody wounded, the harness's rite and custom choice, the tab bar, Phase 1's
client list, the owner's questions written out here).

## Problem

The run cycle has a night before every threshold: watch job slots, Learn more (Scout), Tend,
asking what a member remembers, and the weary/Spent status that work brings. The owner has
dropped all of it. In its place come resting places after encounters 3 and 6, the only source of
recon, healing and new rites and customs, and a run now starts with 2 rites and 2 customs instead
of all 6+6. Consequence entries, the arbiter's Spent machinery, evals, harness bots and the client
all assume the night exists.

## Approach

**The owner's decisions (Odin Mühlenbein, 2026-11-28, in session; recorded as his).** They
supersede the Firm "Camp economy: Night Watch" entry and parts of "Run cycle", "Run end", "Spent
means slow and clumsy", "Consequences per step" (its night-landing entries), "Look" (weary crew
seated) and "Book structure" (the Challenge's night actions) in `concept/decisions.md`:

1. No camp actions before encounters: no watch job slots, no Learn more, no Tend, no asking what
   they remember. The freed half of the Challenge's left page shows what the crew know about the
   encounter, written out (today the *What the crew know* reading).
2. No weary/spent status from camp work; no routine treatment of wounds after each encounter.
3. After encounters 3 and 6 the road brings the crew to a resting place. It offers 4-6 actions of
   its own; the player takes up to 3 per visit; some cost an item (items stay the only currency).
   Actions: gaining items (trade), learning about encounters ahead (recon, the only source of
   recon now), treating wounds, learning new rites and customs.
4. A library of resting places (settlements, oases, another caravan met, and so on), each with its
   own actions, as fixed content generated before release. Paid pictures need the owner's word.
5. A run starts with a random 2 rites and 2 customs of the 6+6; the rest are learned at resting
   places. (One rite and one custom per threshold comes with the in-flight build.)
6. Night-landing consequence entries need a new home or removal; the prompt, evals and harness
   follow; saved runs may break freely; ADR-0021 applies to recon reveals.

**Base.** This plan starts from the end state of `.plans/crew-spread-and-one-custom.md` (one Crew
spread, `MAX_CUSTOMS = 1`, `flagsOf` with the `job` lantern flag, the pictured Set out). That build
must be committed before Phase 1 starts. The follow-up batch
(`.plans/gift-pictures-favicon-and-status-icons.md`, ADR-0028) may land before or between the
phases; see "Interactions" below.

**Two phases, implemented as two `/implement` runs from this one plan**, each leaving a playable,
truthful game and reviewed on its own; Phase 3, the pictures, waits for the owner's word.

- **Phase 1: retire Spent and the night's consequence effects (ADR-0029).** Server, content,
  arbiter, evals, and the few client and harness lines that would otherwise lie. The night keeps
  its jobs, at base slots and with no weariness, until Phase 2. Phase 1 alone moves
  `PROMPT_VERSION` (the prompt and its worked example change), so if the arbiter's judging shifts,
  the cause is this phase.
- **Phase 2: resting places, recon and progression (ADR-0030, ADR-0031).** Run engine, content
  library, API, client, harness, docs. The arbiter is untouched: recon feeds the existing
  `Beliefs.clues` and `Beliefs.scouted`, so the prompt does not move.
- **Phase 3 (the owner's word): resting-place pictures.** Until then the client falls back to the
  camp picture.

### Phase 1 (ADR-0029)

**The agent's choices (claude-code, AI):**

- **Four effects remain:** `item-gained`, `item-lost`, `wound`, `lost`. `rest` goes with Spent
  (nothing makes a member weary, so no entry could target anyone); `scout` goes because recon now
  comes only from resting places (owner's decision 3); `tend-waived`, `camp-job-gained` and
  `camp-job-lost` lose the night they landed on. Alternatives: carrying them to the next resting
  place (an action more or fewer, an action's item waived), not the default because after
  threshold 6 there is no resting place ahead, so the entry would be a silent no-op the arbiter
  could still pick; a new `tended` good effect, new design nobody asked for. Both are Question 1.
- **The 34 retired entries in the eight challenges and the 9 in the two test fixture challenges
  are rewritten, not deleted**, so every asks variant keeps its `met` good and every
  `unmet-at-end` price stays: a good becomes `item-gained` naming an item from `items.yaml` that
  fits its story; `camp-job-lost` becomes `item-lost` where the story is gear lost or spoiled,
  else `wound` with a generic card from `wounds.yaml`; `name`, `when` and any `stakes` line that
  speaks of camps, jobs, Tend or a spent walker are reworded. Entry ids stay where the meaning
  survives (fewer eval edits). Files keep their DRAFT header. The follow-up batch's four picture
  descriptions in `rites.yaml`/`customs.yaml` ride along if that batch has not landed.
- **The arbiter loses Spent whole:** `RosterEntry.weary`; `MemberState.weary/spent`; `SPENT` and
  its liability source; the `rest` branches of `_may_fall_on`, `_falls_on` and `PickStanding`
  (`_rested`, `rested_in`, the once-per-encounter rest refusal); `_without_ended_spent` and the
  `stale_spent` correction kind; `piece_credit._as_spent`; the `SPENT` case in
  `enforce._real_source`; `enforce_story`'s "other than Spent" exception (a fired cost may still
  handle another member's item, ADR-0011's surviving half). The prompt's Spent lines in `_member`
  and the judging rules (`prompt.py` around 150-161, 334-338, 403, 407, 416) and its revision note
  go; `episode.py`'s `fired`/`FiredLiability.source` descriptions stop naming `spent`
  (`spent_on_ask`, items paid to the ask, stays). `prompt_example.py` is rewritten: its
  `camp-job-gained` and `scout` entries become `item-gained`, Bilal arrives fresh and his fumble
  comes from one of his own trait costs, so the example still shows a fired cost and a bad pick.
  Docstrings naming Spent or weary follow (`corrections.py:17`, `setup.py:57`).
- **Run and views: only what Spent and the effects reach.** `aftermath._Carried`, its four cases,
  the `rest` case and `_next_night`'s free scouts go (the exhaustive match forces it);
  `apply_resolution` opens a plain `Night()`. `threshold.py` stops passing `weary`. `views.py`'s
  `Status` loses `weary`. `Night.job_change`, `waivers`, `waivers_left`, `NightView`'s fields, the
  client's `carried()` lines and `tendPayments`' waiver path stay at their defaults (always 0, never
  shown) and are deleted with the whole night in Phase 2, rather than edited now and deleted
  later. Docstrings that promise a waived Tend or weariness are corrected (`state.py:76-79`,
  `night.py:16-18`, `aftermath.py:1-10`). *Reviewers disagreed here:* the simplicity reviewer
  asked to leave the night's fields alone, the architecture reviewer accepted editing them; the
  feature lean and the area's health (the night is deleted one phase later) side with leaving
  them.
- **Evals:** every `weary: true` line in the base cases (7 lines in 6 cases at planning time;
  recount, `anchor.yaml` has uncommitted edits) goes, and their rewording twins inherit; the 14
  base cases whose `expect` names a retired entry follow the rewritten ids or kinds; `why` texts
  that narrate Spent or camp jobs are reworded; `fake_episode.py` stops firing `spent`;
  `fake_picks.py` stops using `rested_in`; `gates.py` drops `stale_spent` from
  `_REPORTED_CORRECTIONS`; `pages.py` drops *arrives Spent*. Old run folders can no longer be
  rescored (content and case hashes change), acceptable as none is in flight.
- **Client and harness, only what would lie:** `names.ts` drops the weary words
  (`forwardStatus`'s *arrives spent*, `campStatus`'s *weary tomorrow*, the `weary` shape);
  `paper.tsx` the seated weary figure; `CrewSpread.tsx:54`'s weary shape; `book.css`'s
  `.fig-box.weary` rules; `types.ts`' `Status`. The `job` lantern flag stays (being on a job is
  still true). `harness/bot.py` drops `weary` from `_FRESHNESS`; `roads.py` drops the *weary
  without a job* check; `harness/README.md:30` follows.

### Phase 2 (ADR-0030, ADR-0031)

**The run cycle.** When the crew cross threshold 2 (the third encounter) or 5, the next
threshold's roll carries a resting place, and the run stands at it: the book opens on a new
**Resting place** spread, and the Challenge spread for the next threshold is already readable
beside it. Up to 3 actions are taken there; Set out for the next threshold closes the visit, as it
closed the night (an untold telling leaves it closed). Alternative: the visit as its own step with
a *Move on* button before the challenge is shown, not the default because the player would trade
and recon blind to what comes next, and it adds a phase to the run, the API and the router
(Question 5).

**The agent's choices (claude-code, AI):**

- **Content (ADR-0030).** `resting_places.yaml`, a list file like `rites.yaml`, of `RestingPlace`:
  `id`, `name`, `picture` (`place.<id>`), `description` (the arrival, as the player reads it) and
  4-6 `RestAction`s: `id`, `name`, `description` (what the player reads), `cost` (0 or 1 item from
  the spares) and `effect`, a union discriminated by `kind`, as `Job` is today:
  - `trade`: `gains`, 1-2 item ids, joining the spares;
  - `recon`: `reveals` (`part` or `clue`) and `ahead` (1-3);
  - `tend`: `scope` (`one`: a walking member's wound the player picks; `all`: every walking
    member's wounds) become their scars;
  - `learn`: `teaches`, 1-3 rite or custom ids; the player picks one the run does not know.
  A model validator requires at least one `recon` action per place, since recon has no other
  source. `checks.py` checks `gains` land on items and `teaches` on rites or customs. No `kind`
  for the place itself: nothing branches on it. The library is six DRAFT places (a salt-market
  town, a palm oasis, a caravan met going the other way, a herders' tent camp, a ruined waystation,
  a well kept for the unseen), within the setting's rules (caravan labour, trade and debt; spirits
  only "the unseen"): two per 8-road, four per later 15-road, with room to vary. Alternatives:
  actions as prose the arbiter applies (rejected: the arbiter only resolves encounters, K2); a
  per-action item price (rejected: any spare pays, as Tend did). `resting_places.yaml` joins
  `_LIST_FILES`, which makes it required: tests that build a minimal setting folder need it.
- **Rolling.** `roll.py` owns where rests sit: `RESTS_EVERY = 3` (today's settlement rule) and the
  private position test; `new_run` samples distinct places from `rng_for(seed, "rests")` onto
  `ThresholdRoll.rest: Id | None` and refuses content with too few places. It also draws
  `START_RITES = 2` and `START_CUSTOMS = 2` (constants in `roll.py`) into `RunState.rites` and
  `RunState.customs` (`rng_for(seed, "rites")`, `"customs"`). Everything else reads
  `road[i].rest`: one source of truth, and no `roll.py` ↔ `rest.py` import cycle.
- **State.** `Night`, `ScoutJob`, `TendJob`, `Job` and the member-keyed `HeardClue` go.
  `RunState.rest: RestStop | None` (`place`, `taken: tuple[TakenAction, ...]`, `closed`).
  `TakenAction` is a union on `kind`, like the jobs: `TradeTaken(action, paid)`,
  `ReconTaken(action, paid)`, `TendTaken(action, paid, healed: tuple[(member, wound), ...])`,
  `LearnTaken(action, paid, learned)`. `ThresholdRecord.night` becomes `rest: RestStop | None`.
- **Knowledge of the road ahead (ADR-0031), kept once.** `RunState.face_up: tuple[FaceUp, ...]`
  (`threshold`, `part`, `action`) and `RunState.clues: tuple[KnownClue, ...]` (`threshold`,
  `clue`, `action`). The place a clue was heard at follows from `content.owner_of(action)`; History
  lists what an action revealed by filtering on its id. `threshold.py` reads the entries for
  `state.position` into `Beliefs(clues, rumours, scouted)`, so the arbiter sees what it saw from
  Scout and ask. *Reviewers disagreed:* the simplicity reviewer would keep recon only on the
  visits and derive knowledge by walking them; the architecture reviewer would keep it only on the
  run. Chosen: on the run, because two readers (beliefs, views) need it by threshold, and the
  record of who revealed it is one field, not a second copy. Rumours stay as rolled (Question 3).
- **Recon's draw.** A `recon` looks at the window of the next `ahead` thresholds from the
  position (cut at the road's end). A threshold in the window counts when it still hides
  something: for `part`, a face-down part; for `clue`, an unheard clue of a face-down part's rolled
  variant. Each counting threshold gets one reveal, drawn from `rng_for(seed, threshold, "recon",
  action_id)` among its candidates (already face-up parts and already heard clues excluded, so
  nothing repeats); a part turned face-up makes that part's clues moot but leaves them in the
  record. A recon whose window holds no counting threshold is refused.
- **Actions: `run/rest.py`, reshaped from `run/night.py`.** `take_action(state, content, request)
  -> RunState` and `RestRefused` (every problem found): the run stands at an open rest; the action
  is the place's and not yet taken; fewer than `ACTIONS_PER_REST = 3` taken; the item paid is
  among the spares when the cost is 1, none named when 0; a `tend: one` names a walking member's
  held wound; a `tend: all` needs a walking member with a wound; a `learn` names an unknown piece
  among `teaches`; a `recon` has something to reveal. `TakeAction` request: `action`, `paid`,
  `patient`, `wound`, `learned` (flat; the kind comes from the action id). `_tended` and the clue
  draw survive as helpers. *Exports:* `take_action`, `TakeAction`, `RestRefused`,
  `ACTIONS_PER_REST`.
- **Exchange: `run/exchange.py`.** `exchange` is part of setting the loadout, free at any time
  before Set out and blind to rests, with its own reason to change (who holds what), so it moves
  out of the night into its own module with `ExchangeRefused` and the walking-member check
  `rest.py` reuses. *Exports:* `exchange`, `ExchangeRefused`.
- **Rites and customs known by the run.** `threshold._run_problems` refuses a rite or custom the
  run has not learned (the arbiter's check stays content-wide). The client and the harness offer
  only the known ones.
- **Aftermath.** `apply_resolution` opens `rest=RestStop(place=road[next].rest)` when the next
  threshold carries one, and moves `state.rest` into the record; `record_spend` closes the rest.
- **API.** `runs.py`: `/night/job` and `/night/ask` go; `/night/exchange` becomes `/exchange`; new
  `POST /runs/{id}/rest/action` taking `TakeAction`, through the shared load-and-refuse helper
  (409 ended or telling, 422 with problems for `RestRefused` and `ExchangeRefused`).
  `views.py`: `Phase` `night` becomes `road`; `settlements` becomes `rests` (positions where
  `road[i].rest` is set); `RunView` gains `rites`, `customs` (known ids), `rest: RestView | None`
  (place id, name, picture, description, each action with its cost, `taken` and its effect as a
  union on `kind` with the player-facing fields; `actions_left`, `closed`) and
  `ahead: tuple[AheadView, ...]` (each later threshold recon reached: index, its `ChallengeView`
  core, face-up parts, clue wordings); `ClueView.member` becomes `place` (the place's name);
  `face_down` stays; `HistoryView.jobs/clues` become `rest: RestVisitView | None` (place name, one
  line per action taken with what it gave). `NightView` and `JobView` go. ADR-0021's projection
  holds: of a threshold not yet crossed only a face-up part's facts and a heard clue's wording,
  never a variant id, `why`, clue id or which part a clue speaks to; a later threshold's core only
  once recon reached it (Question 2). *Debt named:* `views.py` (about 640 lines) stays whole as
  ADR-0021's single projection; when it next grows, it splits along its three sections
  (catalogue, run, telling events) into an `api/views/` package.
- **Client.**
  - `api/`: types (the effect and taken-action unions mirrored), `client.ts` (`takeAction`, the
    exchange path), `useRun` (`BookActions` loses `job`/`ask`, gains `rest`; `OpenRun` stops
    requiring `night`; phase `road`).
  - `camp/` becomes `rest/`: `NightActions`, `watchFlow`, `giveJob` and `JobLine` go;
    `rest/RestSpread.tsx` (left: the place's picture on its stage, name, description placard,
    *Heard of the road ahead* from `run.ahead`; right: three lanterns as actions left, the actions
    as adorned buttons with cost and what they do, disabled when taken, when none are left, or
    while a telling runs); `rest/restFlow.ts`, reshaped from `watchFlow.ts` (pure: the picks an
    action needs, in order, matched on `kind`: item paid, member and wound, piece to learn; and
    why an action is not offered); `rest/RestLine.tsx` from `JobLine` for History. `walking` and
    `exchangeOptions` move to `items/holding.ts` with their tests; `crewPicture` to `art.ts`.
  - `controls.tsx`: `WatchAction` is reshaped into the rest action button.
  - `route.ts` and `Tabs.tsx`: `#rest` and a **Rest** tab, present while `run.rest` is set and not
    closed (after Set out the visit is read in History, and `#rest` resolves to Challenge);
    `resolve` opens it after a told threshold that leads to a rest; `rank` puts it between History
    and Challenge.
  - `ChallengeSpread.tsx`: the left page drops the watch and night actions and writes out `Known`
    (stakes, signs, conditions, rumours, clues with where heard, face-up parts) on a wide book, the
    chip opening it on a narrower one (ADR-0026); rite and custom pickers list
    `run.rites`/`run.customs`; `loadout.ts`'s `slotChoices` drops the `job` flag.
  - `names.ts`/`paper.tsx`: `Flag` keeps only `wounded`; the lantern flag and `campStatus` go;
    `Lanterns` stays, labelled *N of 3 actions left*.
  - `CrewSpread.tsx`: the camp picture becomes the resting place's while at one; no lanterns.
  - `RitesSpread.tsx`: the known rites and customs first, then the unlearned ones subdued with
    *Not yet learned* (Question 4).
  - History: `Entry.tsx`/`busy.ts` read `entry.rest` instead of jobs and clues; header comments
    of `HistorySpread.tsx` and `challenge/known.ts` follow.
  - `road.ts`/`RoadBand.tsx`: the tent marks `run.rests`, labelled with the place's name once
    reached.
  - `art.ts`: `placeArt` keyed by place id, falling back to `uiArt.campWild`.
- **Harness.** `bot.py`'s `_Night` becomes `_Rest`: at an open rest each style takes up to three
  offered actions (cautious: tend, then recon; bold: recon, learn, trade; random: any offered),
  paying with a spare where needed; every style picks its rite and custom from `run.rites`/
  `run.customs`, not the catalogue. `roads.py` posts to `/rest/action`, tallies actions by kind,
  and checks a recon revealed something new and no visit exceeds three.

### Interactions with the follow-up batch (ADR-0028's plan)

Picture descriptions: they can ride along with Phase 1's content edits (one content-hash change).
Gift pictures with tooltips in crew and loadout: unaffected. Bad-status icons: after Phase 1 the
only bad status is a wound, so the batch draws the bandage only; its `job` lantern flag goes in
Phase 2. Dropping *Stepping forward*: unaffected. Favicon: unaffected.

## Changes

### Phase 1

| File | Change |
|------|--------|
| `server/src/narrative_rogue/content/models.py` | `Effect` and `EFFECTS` lose `rest`, `scout`, `tend-waived`, `camp-job-gained`, `camp-job-lost`; the handling-spots comment |
| `server/src/narrative_rogue/content/data/salt_caravan/challenges/*.yaml` (8) | Retired entries rewritten onto remaining effects; camp wording |
| `server/tests/fixtures/content/challenges/{salt-pan-broker,singing-dune}.yaml` | Same, 9 entries |
| `server/src/narrative_rogue/arbiter/setup.py`, `encounter.py` | `RosterEntry.weary`; `SPENT`, `MemberState.weary/spent`, `rest` in `_may_fall_on`, `_crew`'s weary wiring |
| `server/src/narrative_rogue/arbiter/consequences.py`, `corrections.py` | `_without_ended_spent`, `PickStanding`'s rest bookkeeping; `stale_spent` |
| `server/src/narrative_rogue/arbiter/piece_credit.py`, `enforce.py`, `enforce_story.py` | Spent cases and docstrings |
| `server/src/narrative_rogue/arbiter/prompt.py`, `prompt_example.py`, `episode.py` | Spent lines, `_falls_on` rest branch, revision note; the example without Spent or camp effects; field descriptions |
| `server/src/narrative_rogue/run/aftermath.py`, `threshold.py`, `state.py`, `night.py` | `_Carried`, the effect cases, free scouts; no `weary`; docstrings |
| `server/src/narrative_rogue/api/views.py` | `Status` without `weary` |
| `server/src/narrative_rogue/evals/data/cases/*.yaml`, `server/tests/fixtures/cases/anchor.yaml` | `weary`, retired entry ids, Spent narration |
| `server/src/narrative_rogue/evals/fake_episode.py`, `fake_picks.py`, `gates.py`, `pages.py` | Spent and rest handling |
| `server/tests/arbiter_support.py` and the tests under Tests | Follow the removals |
| `client/src/api/types.ts`, `book/names.ts`, `book/paper.tsx`, `crew/CrewSpread.tsx`, `book/book.css`, `testing/fixtures.ts`, `book/names.test.ts` | Weary status, words, figure and its CSS |
| `harness/bot.py`, `harness/roads.py`, `harness/README.md`, tests | `weary` |
| `concept/decisions.md` | The owner's dated entry (all six decisions), striking "Spent means slow and clumsy" and the night parts of "Camp economy", "Consequences per step", "Run cycle", "Run end", "Look" and "Book structure" |
| `.context/decisions/0029-*.md`, `.context/decisions.md` | ADR-0029 promoted; supersedes ADR-0011's stale-Spent part and ADR-0023's night effects |
| `.context/development.md` | The Corrections line on `stale_spent` |

### Phase 2

| File | Change |
|------|--------|
| `server/src/narrative_rogue/content/models.py` | `RestingPlace`, `RestAction`, the four effect models, `PlacePicture`, the recon validator; `Piece` grows |
| `server/src/narrative_rogue/content/loader.py`, `library.py`, `checks.py` | `resting_places.yaml` list file; `Content.resting_places`, `rest_actions`, nested actions in `_inner_pieces`, `picture_of`; `gains`/`teaches` references |
| `server/src/narrative_rogue/content/data/salt_caravan/resting_places.yaml` | New: six DRAFT places |
| `server/tests/fixtures/content/resting_places.yaml`, minimal-setting test helpers | New: two small places; any built setting folder includes the file |
| `server/src/narrative_rogue/run/state.py` | `RestStop`, the `TakenAction` union, `FaceUp`, `KnownClue`; `RunState.rest/face_up/clues/rites/customs`; `ThresholdRoll.rest`; `ThresholdRecord.rest`; delete `Night`, jobs, `HeardClue` |
| `server/src/narrative_rogue/run/night.py` → `run/rest.py` | `take_action`, `TakeAction`, `RestRefused`, `ACTIONS_PER_REST`, recon draw; jobs, ask, slots deleted |
| `server/src/narrative_rogue/run/exchange.py` | New: `exchange`, `ExchangeRefused`, the walking check |
| `server/src/narrative_rogue/run/roll.py` | `RESTS_EVERY`, rests rolled onto the road; `START_RITES`, `START_CUSTOMS` |
| `server/src/narrative_rogue/run/aftermath.py`, `threshold.py`, `__init__.py` | Opens and records the rest; beliefs by position; unlearned rite or custom refused; docstring |
| `server/src/narrative_rogue/api/runs.py`, `views.py` | Routes; views as above, header (ADR-0031) |
| `client/src/api/{types,client,useRun}.ts` | As above |
| `client/src/camp/*` → `client/src/rest/*` | `RestSpread.tsx`, `restFlow.ts`, `RestLine.tsx`; delete `NightActions.tsx`, `watchFlow.ts`, `watchPicker.tsx` (`giveJob`), `JobLine.tsx`, `night.ts` and their tests |
| `client/src/items/holding.ts`, `holding.test.ts` | Gain `walking`, `exchangeOptions` and their tests |
| `client/src/book/{route,Tabs,Spreads,names,paper,controls,road,RoadBand}.ts(x)`, `book.css` | Rest route and tab; flags; lanterns' label; rest action button from `WatchAction`; road marks; rest spread CSS, night CSS deleted |
| `client/src/challenge/{ChallengeSpread.tsx,loadout.ts,known.ts}` | Known written out; run-owned rite and custom choices; no `job` flag |
| `client/src/crew/CrewSpread.tsx`, `rites/RitesSpread.tsx`, `history/{Entry.tsx,busy.ts,HistorySpread.tsx}`, `art.ts` | As above |
| `client/src/testing/fixtures.ts`, client tests | Follow |
| `harness/bot.py`, `harness/roads.py`, `harness/README.md`, tests | Rest play and tally; rite and custom from the run |
| `CLAUDE.md` | `run/`'s description: resting places and exchange, not the night |
| `.claude/skills/narrative-rogue-style/SKILL.md` | Challenge left page, the Resting place spread, lanterns, flags |
| `.context/development.md` | Night lines |
| `.context/decisions/0030-*.md`, `0031-*.md`, `.context/decisions.md` | Promoted; ADR-0031 amends ADR-0021, ADR-0030 supersedes the rest of ADR-0023's night |

*New files:* `run/rest.py` — *Responsibility:* a resting place's actions; *Exports:*
`take_action`, `TakeAction`, `RestRefused`, `ACTIONS_PER_REST`. `run/exchange.py` —
*Responsibility:* moving an item between members and the spares; *Exports:* `exchange`,
`ExchangeRefused`. `rest/RestSpread.tsx` — *Responsibility:* the resting place spread; *Exports:*
`RestLeft`, `RestRight`. `rest/restFlow.ts` — *Responsibility:* the picks an action needs and why
one is not offered; *Exports:* `restStep`, `withChoice`, `whyNot`. `rest/RestLine.tsx` —
*Responsibility:* one action taken, as History says it; *Exports:* `RestLine`.

## Tests

Phase 1:
- `test_arbiter_encounter.py`, `test_arbiter_consequences.py`, `test_arbiter_enforce.py`: the
  Spent and rest tests are deleted; a fired trait cost still lets its member handle another's item.
- `test_run_aftermath.py`: the next night opens plain whatever stood.
- `test_run_night.py`: the waiver-path tests go (no consequence grants a waiver any more).
- `test_evals_cases.py` passes over the rewritten cases (an unknown entry id fails it).
- Harness tests and one rehearsal simulation of whole roads.

Phase 2:
- `test_content_loader.py`: a place with fewer than 4 or more than 6 actions, with no recon, a
  `trade` gaining a non-item, a `learn` teaching a non-rite, are refused.
- `test_run_roll.py`: rests sit on positions 3 and 6, distinct, reproducible; too few places
  refused; 2 rites and 2 customs drawn, reproducible.
- `test_run_rest.py` (from `test_run_night.py`): each kind's effect (trade adds to spares; recon
  `part` and `clue` within the window only, skipping thresholds with nothing hidden, never
  repeating across two recon actions; tend one and all; learn adds the piece); refusals (no open
  rest, closed, fourth action, action repeated or not this place's, unpaid or wrongly paid cost,
  unknown wound, `tend: all` with nobody wounded, piece known already, nothing to reveal).
- `test_run_exchange.py`: the exchange tests, moved.
- `test_run_aftermath.py`: a rest opens before thresholds 3 and 6 only; the record keeps the
  visit; `record_spend` closes it.
- `test_run_threshold.py`: beliefs hold only the current threshold's face-up parts and clues; an
  unlearned rite or custom is refused.
- `test_api_runs.py`: the ADR-0021 leak test plays a recon reaching a later threshold and asserts
  the views hold only its revealed facts and clue wordings and nothing for thresholds recon did not
  reach; the rest route's 409/422 paths.
- `test_api_views.py`: `AheadView`, `RestView`, `HistoryView.rest` as projected.
- Client: `restFlow.test.ts` (picks per kind, why not offered); `route.test.ts` (`#rest` only at
  an open rest, rank, resolve after a told threshold); `loadout.test.ts` (rite and custom choices
  from the run); `busy.test.ts` (rest lines); `names.test.ts` (wounded flag only).
- Harness: `test_bot.py` (each style's choice at a rest; rite and custom from the run),
  `test_roads.py` (tally and checks); one rehearsal simulation of whole roads.
- No tests for DRAFT YAML, copy, CSS or pictures: by eye at 844x390, 1280x720 and 1440x900 on
  ARBITER=rehearsal, free ports, never the owner's servers or `server/runs`.

## Out of Scope

- A paid bake-off re-run after Phase 1's prompt change (Question 7; free checks only here).
- Generating the resting-place pictures (Phase 3, Question 6).
- Meta-progression; forks in the road; a 15-threshold road.
- Reworking clues or rumours as content (reused as they are).
- Splitting `views.py` (debt named above).

## Questions for the owner

Each default above is the recommended option; the implementer follows it unless the owner
answers otherwise.

1. **Where the night's consequences go.** (a) Rewritten onto items and wounds (recommended:
   lean, nothing silent); (b) carried to the next resting place as an action more or fewer or an
   item waived (no-op after threshold 6); (c) also a new *tended* good effect, a wound healed by
   an encounter.
2. **Recon on a later threshold.** (a) Shows that threshold's name and picture with what was
   learned (recommended: a part's facts need their challenge); (b) shows only "the fifth well"
   and the facts; (c) recon reaches only the next threshold (four of eight would then have only
   rumours).
3. **Rumours.** (a) Stay as rolled, heard on the road (recommended: a Firm part of run variation);
   (b) also only from resting places.
4. **Unlearned rites and customs on their spread.** (a) Shown subdued, *Not yet learned*
   (recommended: the player sees what to look for); (b) hidden until learned.
5. **The visit's place in the cycle.** (a) Open beside the next challenge, Set out closes it
   (recommended); (b) its own step with *Move on* before the challenge is shown.
6. **Pictures for six places** (Phase 3): the style kit's Scene row, about $0.09 a call, at most
   two calls each: about $0.55-1.10, cap $1.50. (a) Generate after Phase 2 (recommended);
   (b) after the content is final; (c) not now.
7. **Re-checking the judge after Phase 1's prompt change.** (a) A targeted luna-low run on the
   cases Phase 1 touched, cap $2 (recommended: the bake-off measured the prompt with Spent);
   (b) rehearsal and Haiku only; (c) a full luna-low run (projected by the tool first).
8. **Library size and rolling.** (a) Six places, two per run, uniform (recommended); (b) always
   one settlement among them; (c) more places now.
