---
plan-id: first-playable
title: First playable — one local run of eight thresholds with camp between them and a run end, built for fifteen
status: approved
created: 2026-11-25
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: [ai-risk, cost]
decisions:
  - id: ADR-0016
    title: A run is kept as one JSON file on the server's disk, written whole after each change, with its randomness drawn from one stored seed
    status: proposed
    context: A local single-player run must survive a browser reload and the dev server's reload, and replay the same rolls in tests, with no database yet.
    decision: Store each run as server/runs/<run id>.json (gitignored, the id a uuid4 hex checked before any disk access), replaced atomically after every state change; every random choice draws from a stream seeded by the run's seed and the decision's place.
  - id: ADR-0017
    title: The run engine is its own package, run/, and uses only the arbiter package's exports
    status: proposed
    context: Run state, camp rules and applying an encounter's outcome are a new responsibility that neither the arbiter nor the HTTP layer owns.
    decision: Add server package narrative_rogue.run (state, roll, threshold, aftermath, telling, store); the arbiter stays run-agnostic; run/ and api/ import only what narrative_rogue.arbiter exports, never its modules' internals; api/ routes, projects and holds the running tellings.
  - id: ADR-0018
    title: Beats stream to the player as each is written, through the same incremental turn repair the whole episode uses, and are held back only when the judgement dropped a detail the outcome reads
    status: proposed
    context: The owner's firm wait limit (first beat within about 15 s, concept/decisions.md "Wait before an episode") was set on Luna-low's streamed first beat (bake-off p50 8.7 s, p95 11.4 s); the whole episode takes p50 13.4 s, p95 17.0 s, max 20.2 s, and a retry adds a whole call. The server must never show a detail it later drops or a story it later retries for a moved outcome.
    decision: An incremental reader of the streamed JSON hands each completed beat to TurnRepair, the one per-turn story repair enforce_turn also composes; corrections within a turn are ordered beat by beat; if the judgement dropped an invented fired cost or spent item, or is not whole, nothing is shown until the episode is complete and the retry rule has been applied.
  - id: ADR-0019
    title: A telling runs as a server task owned by one Tellings registry, followed over server-sent events replayable from its first event, and nothing is saved until it ends
    status: proposed
    context: A model call must not die with a browser tab, and a reload mid-story must pick the story up again.
    decision: Set out hands the telling to api/tellings.py's Tellings (built in the lifespan, held on app.state), which holds each run's task, lock and in-memory feed; GET .../telling streams the feed as SSE from the first event or Last-Event-ID; the run file changes only when the telling ends, and any failure in the task ends it as untold with the feed closed.
  - id: ADR-0020
    title: A failed telling is retried on the same model at most three times, and an invalid detail is an invention as gate 5 counts it
    status: proposed
    context: The owner's "When the judge fails" sets what is retried but not how often, nor what counts as an invalid detail.
    decision: Up to 3 attempts per Set out; retry transport errors and timeouts (after a 1 s, then 2 s pause), refusals, unusable or rejected replies, and episodes with two or more INVENTIONS of which one moved an outcome; any other error (auth, a missing key, a bug) ends the telling at once; after the last failure the threshold is left untold and the run unchanged but for its spend, where a call without reported usage counts as unreported, never free.
  - id: ADR-0021
    title: The client receives only what the player may know, projected on the server
    status: proposed
    context: Run state and content hold the rolled parts, consequence lists, belief truth and wound cards the player must discover, and the client is a public bundle.
    decision: api/views.py is the only projection of run state and content into responses; it never includes unrolled or face-down variants of thresholds not yet crossed, consequence lists or their conditions, rumour truth, the hook before its reveal, or wound cards nobody holds.
  - id: ADR-0022
    title: A keyless rehearsal arbiter lets the game be played and tested without a key or spend
    status: proposed
    context: Agents never load server/.env, the client needs whole runs to develop against, and API tests need a streaming model.
    decision: Setting ARBITER=rehearsal makes the API tell encounters with a streaming wrapper around the bake-off's fake arbiter; the default stays live and the setting never reaches the Render blueprint.
type: feature
complexity: complex
---

# First playable: one local run of eight thresholds

Confirmed by Odin Mühlenbein on 2026-11-25: every decision this plan states, with one change to question 2 (the starting crew), which he made: the player picks five of the ten, with an option to randomize.

## Problem

The arbiter returns a checked three-step episode and decides who is lost, but nothing plays a run:
no road is rolled, no crew walks it, no camp happens between thresholds, nothing ends a run, and
the client is an empty title. The owner's decision "First playable" (2026-11-25) asks for one
local run of 8 encounters with camp between them and a run end, on the draft content and the art
that exists, built so the 15-encounter run later changes a number, not the structure.

## Approach

### Where things stand, and what this plan builds on

- **The arbiter is the game's core and keeps its behaviour.** `assemble_encounter`
  (`arbiter/encounter.py`) turns an `EncounterSetup` (`arbiter/setup.py`) into an `Encounter`;
  `resolve_encounter` (`arbiter/resolve.py`) makes one streamed call and returns a `Resolution`
  with the enforced episode, the applied consequences, who is Lost and which items are gone. The
  prompt does not change, so the bake-off's results stay valid.
- **Start from the arbiter as of round 7** (prompt `a7a9bfc6c223`). If `fix/arbiter-round-7` has
  not reached `main` yet, branch from it.
- **The game runs GPT-6 Luna at low effort**, the owner's bake-off result of 2026-11-25
  ("Arbiter model"). `MODEL_CONFIG[ModelTier.small]` still says `high`; it becomes `low`. The
  arms in `evals/arms.py` name their effort, so the bake-off is unaffected.
- **Owner's decisions this plan applies without reopening them:** the run cycle; the challenge
  model with three rolled parts; run variation (conditions, a run-tied hook, 0–2 false rumours);
  Night Watch with Scout and Tend; wounds, Lost, the run ending when fewer than three can walk;
  only the loadout acts; consequences per step with no grade word; when the judge fails; at most
  about 15 s to the first beat (firm); the two-page book with History, Challenge and Camp tabs;
  the Paper Proscenium look; the page turn as the one animation; one item per forward member;
  full auto-battle watching.

Product behaviour the docs leave open is listed under **Questions for the owner**, each with a
recommended answer. Milestone 1 is built on those recommendations; each lives in a constant in
`run/roll.py`, a rule in `run/` or a view, so a different answer is a small change.

### The shape of the build

```
content (YAML) ──► run/roll.py: new_run ──► RunState ──► run/store.py (server/runs/<id>.json)
                                               │
 player's Set out ──► run/threshold.py: encounter_setup ──► arbiter: assemble_encounter
                                                                     │
  api/tellings.py: Tellings ──► run/telling.py: tell (retries) ──► arbiter: resolve_encounter(live=…)
        │ task per run          streamed, checked parts              │ Resolution
        ▼                                                            ▼
  api/feed.py ──SSE──► client                           run/aftermath.py: apply_resolution
                                                                     │
                                                       RunState saved, "told" event with the run
```

- **`run/` is a new package (ADR-0017).** Run state, rolling a run, the night's rules, applying
  an outcome and the retry policy have their own reasons to change; none of them belongs in the
  arbiter, which stays a pure "one encounter in, one resolution out" unit, or in `api/`, which
  stays routing, projection and holding the running tellings. `run/` and `api/` import only what
  `narrative_rogue.arbiter` exports (the full list is in the `arbiter/__init__.py` row).
  Alternatives: growing `api/` into the game (an HTTP module holding game rules), or putting the
  run in `arbiter/` (the arbiter would learn about roads and camps). CLAUDE.md's package list
  gains `run/`.
- **Run state: one JSON file per run (ADR-0016).** `RunState` is a frozen Pydantic model; every
  action is a pure function returning the next state, which `RunStore` writes to a temp file and
  `os.replace`s over `server/runs/<run id>.json`. A run id is a uuid4 hex; anything else is
  refused before the disk is touched. A run resumes wherever it was last saved: at the night
  before its next threshold, or at its end. Alternatives: in memory (lost on every `--reload` and
  server restart), SQLite (a schema and migrations for one player and one record), the shared
  Postgres (the deployed game's eventual home, out of scope here; `RunStore` is the one class a
  database store would replace). The file holds no personal data: no player identity, only
  content ids, choices and episodes.
- **Randomness from one seed (ADR-0016).** A run stores one integer seed. Each random choice
  draws from `random.Random(f"{seed}:{threshold}:{purpose}")`, so a resumed run, a test and a
  bug report reproduce the same roll, and a later choice never shifts an earlier one.
- **Rolled up front, decided at Set out.** The whole road is rolled when the run starts: the
  challenges in order, each one's three parts, its conditions and the rumour heard before it. The
  run-tied hook and its subject are chosen at Set out, because an item hook holds only for an
  item carried forward in this loadout (`arbiter/setup.py:196-218`, `_meets`).
- **Fifteen in mind.** The road length is the constant `ROAD_LENGTH = 8` in `run/roll.py`, beside
  the other game rules (`CREW_SIZE`, `SPARES`, `MAX_FALSE_RUMOURS`); it is a game rule, not a
  per-environment value, and going to 15 needs 15 challenges first, which is a content release
  anyway. Nothing else counts thresholds: the roll draws `ROAD_LENGTH` challenges from the pool
  (a test holds `ROAD_LENGTH <= len(shipped challenges)`; `new_run` raises `ValueError` on a
  smaller pool); settlements fall after every third threshold but the last, which gives 3 and 6
  on an 8-road and 3, 6, 9 and 12 on a 15-road; the false-rumour cap is per run; the road band
  and History list scale with the road.

### Streaming the episode (ADR-0018, ADR-0019)

**Why it stays in the first playable.** The owner's wait limit is firm: "at most about 15 seconds
from committing the loadout to the first beat … only GPT-6 Luna at low effort fits (about 9 s)"
(`concept/decisions.md:44`). That 9 s is the streamed first beat; the latest bake-off measures
first beat p50 8.7 s / p95 11.4 s against a whole episode at p50 13.4 s / p95 17.0 s / max 20.2 s
(`server/eval-results/2026-11-25_0205_luna-low/summary.md:27`). Waiting for the whole episode
breaks the limit at p95, and any retry adds a whole call before anything shows.

**Built in two steps inside milestone 1**, so the slice is playable before the riskiest part
lands. Step one tells whole: the telling task, feed and events exist, `tell` publishes
`parts_of(final episode)` after a kept attempt (the path a held-back telling needs anyway), and
the player waits for the whole episode. Step two adds the reader, `LiveEpisode`, the enforce
split and `retold`, with no change to the client's events.

The episode's JSON is written judgement first, then three turns of beats, then the aftermath
(`arbiter/episode.py`). The judgement decides every gain and loss before the first beat exists,
and of what enforce drops as invented only a fired cost or a spent item can move an outcome
(`arbiter/dropped_effect.py`). That makes streaming safe:

1. A LangChain callback handler, `LiveEpisode` (`arbiter/live_episode.py`), sits beside
   `StreamTimer` on the arbiter's streamed call and feeds the visible text (`engine.streaming.
   visible_text`, the reader `StreamTimer` uses) to an incremental reader, `EpisodeReader`
   (`arbiter/episode_stream.py`), which reports each part the moment its JSON closes, in the
   order it closes: the judgement, a turn's title, each beat, the end of each turn. The schema is
   bound as `json_schema` (`engine/llm.py:293`), so the order is the schema's.
2. When the judgement closes, `enforce_judgement` repairs it and `clamp_judgement` applies the
   consequence rules, exactly as `enforce` does within the whole episode. `LiveEpisode` holds
   the attempt back (shows nothing more of it) when: an invented fired cost or spent item was
   dropped (keeping or retrying needs the whole episode's invention count, below); the judgement
   does not have exactly three turns (`enforce` rejects it, `enforce.py:228-234`); or a story
   part arrives before the judgement. A held-back story is published only once the episode is
   complete and kept.
3. Otherwise each turn's beats go through a `TurnRepair` (`arbiter/enforce_story.py`), the same
   incremental unit `enforce_turn` composes: challenge-id repair, drop check, the kept count with
   its trim past 5, then references, lights and pictures for a kept beat. Each kept beat is
   published as a `ShownBeat`; at the end of each turn a `StepEnded` carries that step's applied
   consequence (`applied_from_judgement` on the clamped judgement), since a step's consequence
   card closes its step (the style skill's encounter-step spread). A turn that ends with no kept
   beat publishes nothing more; the final enforce rejects it and the telling retries.
4. When the call returns, `resolve_encounter` enforces the whole episode as today. That result is
   the authority. It equals what was streamed, because both run the same units on the same text;
   a test holds that `parts_of(final episode)` equals the streamed sequence.

**The enforce split this needs.** `arbiter/enforce.py` is about 650 lines, and the round-4 and
round-6 follow-ups named it near its size tripwire. Streaming needs the per-turn story repair to
take beats one at a time, which is the seam this task strains, so the split is part of the work:
the beat, picture and aftermath repairs move to `arbiter/enforce_story.py`, the shared repair log,
list helpers, limits and `EpisodeRejected` to `arbiter/repair_log.py`, and `enforce.py` keeps the
judgement checks and `enforce()`'s composition.

- **What changes in behaviour: only the order of corrections within one turn.** Today `_turn`
  (`enforce.py:430-456`) works pass by pass over the whole turn (challenge-id repair on every
  beat, then drops, then the trim, then references and pictures of kept beats). `TurnRepair` does
  the same steps per beat, so corrections are now ordered beat by beat; this is the canonical
  order.
- **What does not change: which corrections there are.** The drop check still precedes the trim,
  and the trim still precedes references, so a sixth kept beat is trimmed as `shape` before its
  references are read, and the INVENTIONS count (gate 5, ADR-0020) is identical.
- **`with_effects` is unaffected.** Put-backs come only from judgement corrections, which are
  logged before any story correction (`enforce.py:130-137`), so their positions do not move.
- The existing ordered assertions each hold one pass (`test_arbiter_enforce.py:118`, `:342`,
  `:359`, `:951`) and stay as they are; a new test pins the per-beat order across mixed repairs.
  The round-4 fired-cost split is a different seam and stays queued.

**Where the Simplicity and Architecture reviews disagreed.** Simplicity proposed a milestone 1
without streaming (Set out awaits the whole telling), which would also drop the enforce split;
Architecture judged the split right-sized for the seam streaming strains. This is a feature, so
the lean is the health of the touched area: streaming stays because the owner's limit is firm and
measured on the streamed first beat (above), and with it the split, since `enforce.py` is already
past the point where two follow-ups flagged it and a second composition of its turn pipeline in
`LiveEpisode` would drift. Simplicity's concern about risk is met by the build order above: the
whole-telling slice is playable first.

**The telling is a server task (ADR-0019).** Set out validates the loadout and hands the telling
to `Tellings` (`api/tellings.py`), built in the app's lifespan and held on `app.state`. It owns,
per run, the lock, the `TellingFeed` and the `asyncio` task (a strong reference, so the task is
never collected mid-call), and answers whether a run is being told. The task runs `tell`, then
`apply_resolution` or `record_spend`, saves, publishes `told` or `untold`, and closes the feed;
any exception on that path is logged with its traceback and ends the telling as `untold` with
the run as last saved, so no listener hangs and no run is stuck in `telling`. On shutdown it
cancels and awaits its tasks. `GET /api/runs/{id}/telling` streams the feed as server-sent events
from the first event, or from `Last-Event-ID` when the browser's `EventSource` reconnects; once
the feed is closed and the listener has its last event it answers 204, which stops `EventSource`
reconnecting. The client also closes its `EventSource` on `told` or `untold`. A closed tab does
not stop the telling; its outcome is applied and saved, and the reopened page follows the feed
from its first event. The run file changes only when the telling ends, so a server restart
mid-story leaves the run at its night with nothing lost but the call. Alternatives: a POST whose
response is the stream (the call dies with the connection, and a reload loses the story);
WebSockets (two-way, which nothing here needs). SSE is written by hand on a `StreamingResponse`:
no new dependency.

**Events the client receives:** `step` (turn, title), `beat` (turn, actor, line, pictures,
lights, close-up, item), `step-end` (turn, the consequence in the story's words with its kind and
target, or none), `retold` (an attempt failed after parts were shown: discard them), `told` (the
epilogue, its picture, the debrief, the reveal, and the updated run view, sent after the save),
`untold` (every attempt failed, or the telling could not finish; the run view, unchanged but for
its spend). Each carries ids, and the client names them from the catalogue and the run view.

### When the judge fails (ADR-0020)

The owner's rule, applied per attempt in `run/telling.py`, with at most `MAX_ATTEMPTS = 3`:

- **Retried on the same model:** a transport error or timeout (`engine.retry.is_retryable_error`
  says which), each attempt bounded by `ATTEMPT_TIMEOUT_S = 120` and followed by a pause of
  `RETRY_PAUSES_S = (1.0, 2.0)` before the next, the doubling `retry_with_backoff` uses (not
  reused itself: its loop retries only exceptions, while a telling also retries a kept episode
  with a moved outcome and publishes between attempts); an `ArbiterFailure` (refusal,
  unparseable, truncated, rejected), retried at once.
- **Ended at once, as untold:** any other exception from the call (an auth error, a
  `MissingApiKeyError` when `ARBITER=live` has no key, a bug), logged with its traceback. It
  never succeeds on retry.
- **Kept:** an episode with one invalid detail, shown without it; one with two or more, unless a
  dropped detail moved an outcome (`Correction.moved_outcome`), which is retried. An invalid
  detail is a correction of a kind in `arbiter.corrections.INVENTIONS`, the reading gate 5
  already uses; misplaced real ids and shape trims are repairs, not inventions.
- Only a dropped fired cost or spent item can move an outcome, and a judgement with such a drop
  is held back (above), so the moved-outcome retry never follows a shown beat. A `retold` event
  follows shown beats only when the call itself failed mid-story.
- **After the third failed attempt** the threshold is untold: no state change but the spend
  record, and the player can Set out again (question 16).
- **Spend.** Every attempt counts as a call. Its cost is the reported one (`Resolution.usage`,
  `ArbiterFailure.usage`); a timeout or transport error, and a reply without usage, count as a
  call with unreported cost, never as free, as the bake-off counts them (`resolve.py:95`,
  `evals/records.py:17`). The spend is logged with the run id and threshold: the per-encounter
  half of the owner's cost transparency.

### What the client may see (ADR-0021)

`api/views.py` is the only code that turns run state and content into responses. It sends a
challenge's fixed core (name, kind, picture, opening, signs, stakes), the threshold's conditions,
and what the crew know: rumours (never marked true or false), clues heard and parts turned
face-up (milestone 2). It never sends unrolled or face-down variants of a threshold not yet
crossed, consequence lists or their `when` texts, a rumour's truth, the hook before its reveal,
or wound cards nobody holds; the catalogue carries crew, items, stances, rites and customs, which
the player sees anyway. A crossed threshold's reveal names its rolled parts and hook by design. A
test serializes every view and event of a rolled run and asserts none of those ids or texts
appear for thresholds not yet crossed.

### Playing without a key (ADR-0022)

Agents never load `server/.env`, and the client needs whole runs to develop against. With
`ARBITER=rehearsal` the API builds a `RehearsalArbiter` (`api/rehearsal.py`): the bake-off's
`FakeArbiterChatModel` with permissive per-turn expectations (good, bad or none), wrapped to
stream its JSON in chunks through LangChain's token callbacks with a short pause, so the whole
path (reader, live repairs, feed, retries) runs as it does live. The default is `live`;
`ARBITER` is excluded from `render.yaml` as local-only. The game's import of `evals.fake_model`
is confined to that one module. Alternative: a second hand-written fake under `api/`, copying an
episode writer the bake-off already keeps legal.

### The client

React and Tailwind as scaffolded; no router or state library. Milestone 1 builds the units the
book keeps (API client, types, the playback reducer, loadout rules, picture resolution) and plain
pages; milestone 3 dresses them as the Paper Proscenium book. TypeScript types mirror
`api/views.py` by hand: a handful of models, where a generated client would add a build step and
a dependency for little.

Pictures: beats name picture ids (`crew.<id>`, `item.<id>`, `challenge.<id>.main`, `mood.<id>`,
`rite.<id>`, `custom.<id>`, `vignette.<id>`). `pictureArt(id)` in `client/src/art.ts` resolves the
first three kinds to the existing art; the rest have none yet, so a page falls back to the
actor's portrait or the challenge plate in milestone 1, and to the style skill's cut-paper glyphs
in milestone 3. Never a grey box or a broken image.

### Milestones

Each ends playable or demoable. Milestone 1 is specified in full below. Milestones 2, 3 and 4 are
sketched with their key choices only; each gets its own plan, with its state changes, views,
routes and tests, before it is built.

**M1 — one threshold end to end (vertical slice).** Start a run; the first threshold's challenge
with its signs, conditions and rumour on a plain left page; the loadout on the right page (up to
three crew, a stance and their one item each, a rite, up to two customs); Set out; the episode
onto plain pages with its pictures, each step closing with its consequence in the story's words;
the epilogue, debrief and reveal; the outcome applied and saved; "The road goes on" shows the next
threshold, with no camp between, and a plain line when the run ends. A reload mid-story follows
the telling again from its first event. Built in two steps: told whole first, then streamed beat
by beat (above).

**M2 — the night watch and what the crew know.** The night before each threshold (the run opens
with one): two job slots, three at a settlement, plus or minus a job carried from the last
threshold's consequences, never fewer than one; Scout turns a chosen part of the next threshold
face-up; Tend turns a wound into its scar for a job and an item, the item waived by a good word
carried from a consequence; the wounded may only tend themselves; a worker is weary at the next
threshold and arrives Spent if sent forward. Free: exchange items between members and spares, and
ask one member what they remember (one true clue). Consequences land in the night: a free
scouted part, a job more or fewer, Tend's item waived, each read from the last threshold's
record; spoils are already among the spares. Clues, rumours and face-up parts reach the arbiter as
`Beliefs`. A plain run end page and a plain History list. Key choices: a new module
`run/night.py` holds the night's rules (slots, jobs, asking, exchange, each a pure function
returning the next state or a refusal); per question 21, a job takes effect when assigned and
Set out ends the night, so the night and the next threshold's preparation are one phase, as the
prototype's Learn more on the Challenge page already shows; new routes `POST
/api/runs/{id}/night/job`, `/night/ask`, `/night/exchange`. Its plan names the state it adds
(clues heard, parts face-up per threshold, the night's jobs, who is weary from which job).

**M3 — the book.** The Paper Proscenium look from `.claude/skills/narrative-rogue-style/`
(`prototypes/wings.html` and `references/book-css.md` are the source of truth): the two-page
spread at its aspect ratio with tabs on top (History, Challenge, Camp), clickable chips and
pickers with keyboard support, the watch-job actions with their lanterns and pinned busts, the
Set out arch, crew spreads with the stage-wings switcher, the encounter-step spreads with
consequence cards by paper kind, the road band, the cut-paper glyphs for missing art, and the
four-strip page turn (900 ms, the reduced-motion crossfade and the timer fallback). Phone held
sideways at 844x390. Key choices: the prototype's CSS ported as one global stylesheet over the
Tailwind tokens (the deckled clip-paths generated once into custom properties, as the prototype
does); hash routes (`#challenge`, `#camp`, `#history`, `#crew-<id>`, `#step-<n>`) as in the
prototype; the page turn is one component wrapping the spread, with no animation library.

**M4 — the run's frame, and ready to playtest.** The run end spread; the History tab re-reading
past episodes (`GET /api/runs/{id}/history/{index}`, rendered from the stored episode through the
same `parts_of` sequence and a client `fromParts`); the page that covers the wait before the
first beat; "Begin a new run" over an open run, with a confirmation (question 20); a scripted
rehearsal run over a whole road in the API tests; then the owner's first live run, with the run's
spend in the log.

## Changes

Milestone 1, in full. Paths under `server/src/narrative_rogue/` unless they start with `server/`,
`client/`, `.context/` or name a root file. Rows marked *(step 2)* land with streaming; the rest
make the whole-telling slice.

### Arbiter: streaming and the enforce split

| File | Change |
|------|--------|
| `engine/llm.py` | `MODEL_CONFIG[ModelTier.small]` effort `high` → `low`, with the comment citing the owner's bake-off result of 2026-11-25. |
| `engine/streaming.py` | *(step 2)* `_visible_text` becomes public `visible_text`; `StreamTimer` uses it as before. |
| `arbiter/episode_stream.py` (new) | *(step 2)* `EpisodeReader`: fed visible text chunk by chunk, keeps its scanner state between chunks (a string split across chunks is resumed, never half-read), and returns the parts each chunk completes, in the order they close, as `RawPart`s: `JudgementText(json)`, `TurnTitle(turn, title)`, `BeatText(turn, position, json)`, `TurnClosed(turn)`. Objects inside `judgement.turns` and braces or keys inside strings are skipped. `first_beat_offset` moves here from `episode.py` and becomes the end offset of the first `BeatText`, so one scanner serves both. |
| | *Responsibility:* reading an episode's JSON as it streams. *Exports:* `EpisodeReader`, `RawPart` and its four kinds, `first_beat_offset`. |
| `arbiter/episode.py` | *(step 2)* Loses `first_beat_offset`, `_Container`, `_is_first_beat`, `_string_end` and `_decoded`; the docstring now covers the schema only, and the comment above `Episode` (lines 258-259) names `episode_stream.first_beat_offset`. |
| `arbiter/repair_log.py` (new) | *(step 2)* `enforce.py`'s `_Log`, `_Indexed`, `_indexed`, `_values`, `_kept`, `_within` and `_first_of_each`, moved unchanged and made package-public, with `TURNS`, `MAX_BEATS_PER_TURN`, `MAX_PICTURES_PER_BEAT` and `EpisodeRejected` (`enforce.py:105-111`), so `enforce_story` and `enforce` both import them without a cycle. |
| | *Responsibility:* the shared terms of a repair: its log, its limits, its rejection. *Exports:* `RepairLog`, `Indexed`, `indexed`, `kept`, `within`, `first_of_each`, `TURNS`, `MAX_BEATS_PER_TURN`, `MAX_PICTURES_PER_BEAT`, `EpisodeRejected`. |
| `arbiter/enforce_story.py` (new) | *(step 2)* Moved from `enforce.py`: `_cost_takers`, `_beat_problem`, `_beat_drop_kind`, `_real_piece`, `_beat`, `_with_challenge_id`, `_with_liability_holder`, `_items_usable`, `_beat_references`, `_beat_pictures`, `_aftermath`. New `TurnRepair(turn_index, *, encounter, cost_takers, log)`: `add(position, beat) -> Beat \| None` runs, for one beat, the challenge-id repair, the drop check, the kept count (a kept beat past `MAX_BEATS_PER_TURN` is trimmed as `shape`), then references, lights and pictures for a kept beat; `close() -> tuple[Beat, ...]` returns the kept beats or raises `EpisodeRejected` when there are none. `enforce_turn(turn, index, encounter, cost_takers, log)` feeds every beat to one `TurnRepair` and closes it; it replaces `_turn`. Corrections within a turn are ordered beat by beat (Approach). |
| | *Responsibility:* making the told story legal for its encounter: beats, their references and pictures, the aftermath. *Exports:* `TurnRepair`, `cost_takers`, `enforce_turn`, `enforce_aftermath`. |
| `arbiter/enforce.py` | *(step 2)* Keeps the judgement checks and `enforce()`, which now calls `enforce_story` with the same `RepairLog`. New public `enforce_judgement(judgement, encounter) -> tuple[Judgement, bool]`: the judgement repaired as `enforce` repairs it, and whether a dropped invention is one the outcome reads (one given a put-back: a fired cost or a spent item). The docstring points at the split. |
| `arbiter/consequences.py` | *(step 2)* New `clamp_judgement(judgement, encounter) -> tuple[Judgement, list[Correction]]` holding today's `clamp_consequences` body, which reads only `episode.judgement` (`consequences.py:75-111`), and `applied_from_judgement(encounter, judgement)` holding `applied_consequences`' body (`:114-123`); `clamp_consequences` and `applied_consequences` become their `Episode` wrappers, so every caller stays as it is. |
| `arbiter/live_episode.py` (new) | `parts_of(episode, consequences)`: the `ShownPart` sequence of a finished episode (`StepOpened`, `ShownBeat`s, `StepEnded` per turn), used by step 1's whole telling, a held-back telling and later History. *(step 2)* `LiveEpisode(encounter, publish)`: a `BaseCallbackHandler` with `run_inline = True` that feeds `on_llm_new_token`'s `visible_text` to an `EpisodeReader` and publishes `ShownPart`s. On `JudgementText`: validate, `enforce_judgement`, `clamp_judgement`; hold back for good if the outcome-read drop flag is set or the judgement does not have `TURNS` turns. A `TurnTitle` or `BeatText` before the judgement: hold back. On `TurnTitle`: `StepOpened(turn, title)` and a fresh `TurnRepair` for that turn (turns past the third ignored). On `BeatText`: validate, then `TurnRepair.add`, publishing `ShownBeat(turn, beat)` unless dropped. On `TurnClosed`: `StepEnded(turn, consequence)` from `applied_from_judgement` on the clamped judgement, unless the turn kept no beat. A part that fails validation is skipped; the final parse then fails and the telling retries. `shown` says whether anything was published. |
| | *Responsibility:* turning a reply, streamed or finished, into the parts the player may be shown. *Exports:* `LiveEpisode`, `ShownPart`, `StepOpened`, `ShownBeat`, `StepEnded`, `parts_of`. |
| `arbiter/resolve.py` | *(step 2)* `resolve_encounter(..., live: LiveEpisode \| None = None)`: when given, it joins `StreamTimer` in the call's callbacks. Imports `first_beat_offset` from `episode_stream`. The docstring's "belongs to the game's future API caller" names `run/telling.py`. |
| `arbiter/setup.py` | New public `hook_subjects(content, setup, hook_id) -> tuple[str, ...]`: the roster members who meet the hook by `_meets`, in roster order (empty for a `nobody` hook), so the run picks a subject `find_setup_problems` accepts by the same rule. Line 3's "the run engine (for now an eval case)" names `run/threshold.py` and the eval cases. |
| `arbiter/__init__.py` | Exports what `run/` and `api/` use, and nothing else is imported from the arbiter's modules: `EncounterSetup`, `RolledParts`, `RosterEntry`, `ForwardPick`, `Loadout`, `Beliefs`, `find_setup_problems`, `hook_subjects`, `assemble_encounter`, `resolve_encounter`, `Resolution`, `ArbiterFailure`, `AppliedConsequence`, `Episode`, `INVENTIONS`, `LiveEpisode`, `ShownPart`, `StepOpened`, `ShownBeat`, `StepEnded`, `parts_of`. |
| `content/models.py` | The `EFFECTS` comment (lines 133-136): "later the run engine" names `run/aftermath.py`. |
| `server/tests/test_arbiter_episode.py` | *(step 2)* Loses the `first_beat_offset` tests and import (they move to `test_arbiter_episode_stream.py`). |
| `server/tests/test_arbiter_resolve.py` | *(step 2)* Imports `first_beat_offset` from `arbiter.episode_stream`. |

### The run engine (new package `run/`)

| File | Change |
|------|--------|
| `run/__init__.py` (new) | Package docstring: the run engine; uses only `narrative_rogue.arbiter`'s exports (ADR-0017). |
| `run/state.py` (new) | Frozen Pydantic models, stored as JSON. `ForwardChoice(member, stance, carries_item)` and `SetOut` (forward: up to three `ForwardChoice`s, rite or None, customs): the player's choice, stored in the record. `ThresholdRoll`: challenge id, `RolledParts`, condition ids, rumour ids heard before it. `CrewState`: member id, held item id or None, unscarred wound card ids, scar ids, `weary`, `lost_at` (threshold index) or None. `ThresholdRecord`: index, challenge, the `SetOut`, hook id and hook subject, the enforced `Episode`, the applied consequences as (turn, entry id, target), members lost, items gone, items gained, attempts, cost. `RunEnd`: `arrived` or `too-few-walk`, at which threshold. `Spend`: calls, dollars, calls with unreported cost. `RunState`: id (uuid4 hex), seed, content hash, created, `road`, `position` (index of the next threshold), `crew`, `spares`, `history`, `spend`, `ended`; properties `walking` and `next_threshold`. M2's night reads the last record's consequences; nothing is stored twice. |
| | *Responsibility:* the run's state, its records and the player's stored choices. *Exports:* `RunState`, `CrewState`, `ThresholdRoll`, `ThresholdRecord`, `SetOut`, `ForwardChoice`, `RunEnd`, `Spend`. |
| `run/roll.py` (new) | `new_run(content, *, seed, road_length=ROAD_LENGTH) -> RunState` and `rng_for(seed, *where) -> random.Random`. Draws `road_length` distinct challenges in random order (`ValueError` if the pool is smaller); per threshold one variant per slot; two conditions with chance `TWO_CONDITIONS_CHANCE = 0.5`, else one, at most one per family; one rumour with chance `RUMOUR_CHANCE = 0.75`, drawn from the challenge's rumours that keep the run's false rumours (those whose variant was not rolled) within `MAX_FALSE_RUMOURS = 2`, else none; `CREW_SIZE = 5` members from the roster, one item each, and `SPARES = 3` more as spares, all distinct. The constants carry the recommended answers to questions 1–3 and 10. |
| | *Responsibility:* rolling a new run from the content. *Exports:* `new_run`, `rng_for`, `ROAD_LENGTH`, `CREW_SIZE`, `SPARES`, `MAX_FALSE_RUMOURS`. |
| `run/threshold.py` (new) | `encounter_setup(state, content, set_out) -> ThresholdSetup` (the `EncounterSetup`, hook id, hook subject), raising `LoadoutRefused(problems)`. First the run's own rules: the run not ended, no id the loaded content lacks (after a content change), each forward member walking and listed once, an item only the one that member holds, the same item id at most once, at most two customs. Then the roster (walking members with their wounds, scars and weary flag), the beliefs (the rumours heard; clues and face-up parts from M2), and the hook: every (hook, subject) pair from the challenge's hooks and `hook_subjects`, one drawn with `rng_for(seed, index, "hook")`; else its `nobody` hook with no subject; else none. Then `find_setup_problems`, whose problems join the same refusal. |
| | *Responsibility:* turning the player's Set out into the arbiter's setup for the next threshold. *Exports:* `ThresholdSetup`, `LoadoutRefused`, `encounter_setup`. |
| `run/aftermath.py` (new) | `apply_resolution(state, content, threshold_setup, set_out, resolution, *, attempts, spend) -> RunState`: each applied `wound` adds its card to its member; `items_gone` empties the holder's hand; `members_lost` sets `lost_at`, and a lost member's remaining item goes to the spares (question 15); `item-gained` adds its item to the spares (a second copy of an id is kept; the loadout rule keeps it to one per threshold, question 22); `scout`, `camp-job-gained`, `camp-job-lost` and `tend-waived` change nothing now (the record keeps them for M2's night); `rest` needs nothing after the encounter; weary is cleared for everyone; the attempts' spend is added; the record is appended; `position` advances; `ended` is set when fewer than `WALKING_TO_GO_ON = 3` walk, else when the road is done. A `match` over the closed `Effect` type with an exhaustive `assert_never`, so a new effect fails the type check here too. `record_spend(state, spend) -> RunState` for an untold threshold. |
| | *Responsibility:* applying a resolved encounter to the run, and ending it. *Exports:* `apply_resolution`, `record_spend`, `WALKING_TO_GO_ON`. |
| `run/telling.py` (new) | `tell(encounter, *, model_for, publish) -> Told \| Untold`: up to `MAX_ATTEMPTS = 3` calls of `resolve_encounter(encounter, chat_model=..., live=...)`, each under `asyncio.wait_for(..., ATTEMPT_TIMEOUT_S)`. `model_for` is None for the live game (so `resolve_encounter` builds Luna at the configured effort) or a function of the encounter and attempt returning the rehearsal model. Retries, pauses, ends and keeps as "When the judge fails" above; publishes `Retold` before an attempt that follows shown parts; publishes `parts_of(...)` after a kept attempt that showed nothing (step 1, held back, or a model that did not stream). `Told` carries the `Resolution`, the attempts and their `Spend`; `Untold` the attempts, the `Spend` and the last failure kind (`error` for an exception that ended it at once). |
| | *Responsibility:* telling one encounter as the owner's "When the judge fails" says. *Exports:* `tell`, `Told`, `Untold`, `Retold`, `MAX_ATTEMPTS`, `ATTEMPT_TIMEOUT_S`. |
| `run/store.py` (new) | `RunStore(directory)`: `save(state)` (writes `<id>.json.tmp`, then `os.replace`), `load(run_id)` (an id that is not a uuid4 hex raises `RunNotFound` before any path is built; a missing file `RunNotFound`; a file that no longer validates `RunUnreadable` naming the file), `latest_open()` (the run not ended with the latest `created`). `RUNS_DIR` is `server/runs`, resolved from the package's own path, not the working directory. A content hash differing from the loaded content is logged as a warning on load. |
| | *Responsibility:* keeping runs on disk. *Exports:* `RunStore`, `RUNS_DIR`, `RunNotFound`, `RunUnreadable`, `is_run_id`. |

### API

| File | Change |
|------|--------|
| `api/app.py` | Composition root: a lifespan loads the content once (`load_content(DEFAULT_SETTING_DIR)`), builds `RunStore(RUNS_DIR)`, the model factory from `settings.arbiter` and `Tellings(store, content, model_for)`, keeps them on `app.state`, includes the runs router, and on shutdown awaits `tellings.close()`. The health route is unchanged. |
| `api/tellings.py` (new) | `Tellings(store, content, model_for)`: per run, a lock, the current `TellingFeed` (kept until the run's next Set out) and the task. `start(state, threshold_setup, set_out, encounter)` starts the task under the run's lock (refusing when one is running); `is_running(run_id)`; `feed(run_id)`; `close()` cancels and awaits every task. The task body: `tell`, then `apply_resolution` on `Told` or `record_spend` on `Untold`, save, publish `told` or `untold` with the run view, close the feed; an exception anywhere is logged with its traceback and published as `untold` (kind `error`) with the run as last saved. The rehearsal model's seed is `f"{run.seed}:{index}:rehearsal:{attempt}"`. |
| | *Responsibility:* the tellings in progress and the task that carries a Set out to a saved run. *Exports:* `Tellings`. |
| `api/runs.py` (new) | `APIRouter`, routes only, with dependencies `get_content`, `get_store` and `get_tellings` reading `app.state` (tests override them; the later per-player quota and spend cut-off attach here). `GET /api/content` (the catalogue); `POST /api/runs` (roll and save a new run with a fresh seed; 409 while a run is open, until question 20 lands in M4); `GET /api/runs/current` (404 when none is open); `GET /api/runs/{id}`; `POST /api/runs/{id}/set-out` (409 when the run has ended or a telling is running, 422 with the problems on `LoadoutRefused`, else `tellings.start` and 202); `GET /api/runs/{id}/telling` (SSE from the feed, honouring `Last-Event-ID`; 204 when the feed is closed and the listener has its last event; 404 when the run has no feed). Every `{id}` is checked with `is_run_id` first: 404 otherwise. |
| | *Responsibility:* the HTTP routes of a run. *Exports:* `router`, `get_content`, `get_store`, `get_tellings`. |
| `api/views.py` (new) | Response models and projections (ADR-0021). `CatalogueView`: crew with their traits' gift and cost, history and picture id; items, stances, rites, customs. `run_view(state, content, *, telling: bool) -> RunView`: id, position, road length, the road's past names and pictures, `phase` (`telling` when told, else `ended` or `night`), crew with status (`lost`, else `wounded` with an unscarred wound, else `weary`, else `fresh`), held item, held wound cards and scars, spares, the next threshold's `ThresholdView`, history summaries with gained and lost in the story's words, the end. `ThresholdView`: the core, the conditions with their descriptions, what is known (rumours by wording). Event payloads for each `ShownPart`, `retold`, `told` (epilogue, picture, debrief, and the reveal: each rolled part's slot label and facts, the hook's line and its subject, the deciding lines) and `untold`. A consequence travels as `gained` (good) or `lost` (bad), with `grave` marked, never a grade word. |
| | *Responsibility:* what the player may see of run state and content. *Exports:* `CatalogueView`, `RunView`, `catalogue_view`, `run_view`, `event_payload`. |
| `api/feed.py` (new) | `TellingFeed`: `publish(name, payload)` appends a numbered event and wakes listeners; `close()`; `closed` and `last_id`; `listen(after)` yields the events after a number, then live ones, until closed; `sse(event)` formats the `id:`, `event:` and `data:` lines. |
| | *Responsibility:* one telling's events, replayable for any listener, as server-sent events. *Exports:* `TellingFeed`. |
| `api/rehearsal.py` (new) | `RehearsalArbiter(encounter, seed, pause_s)`: a subclass of `evals.fake_model.FakeArbiterChatModel` with permissive expectations per turn (good, bad or none, built as `evals/picks.py` builds the cases'), declared with `streaming=True` and an `_astream` that yields the fake's JSON in chunks of about 40 characters with `pause_s` between them, the last chunk carrying the fake's `usage_metadata` and finish `response_metadata` (`fake_model.py:162-170`), so LangChain fires token callbacks as it does for `ChatOpenAI` and `resolve` records usage. `pause_s` defaults to 0.05; tests pass 0. |
| | *Responsibility:* the keyless stand-in arbiter (ADR-0022). *Exports:* `RehearsalArbiter`. |
| `settings.py` | `arbiter: Literal["live", "rehearsal"]` from `ARBITER` (default `live`; anything else a `ValueError`). |
| `server/env.example` | `ARBITER`, commented as optional and for local development only. |
| `server/tests/test_render_blueprint.py` | `NOT_IN_BLUEPRINT["ARBITER"]` = "local development only: a keyless stand-in arbiter". |
| `.gitignore` | `server/runs/`. |

### Client

| File | Change |
|------|--------|
| `client/src/api/types.ts` (new) | Types mirroring `api/views.py`: `Catalogue`, `RunView`, `ThresholdView`, `SetOutRequest`, and `TellingEvent` as a union by event name. |
| `client/src/api/client.ts` (new) | `getCatalogue`, `startRun`, `currentRun` (null on 404), `getRun`, `setOut` (throws the server's problems on 422), and `followTelling(runId, onEvent, onGone) -> () => void` over `EventSource`, one listener per event name; it closes the `EventSource` itself on `told` or `untold`, and on an error that leaves it closed (a 204 or 404) closes it and calls `onGone`, so the page reloads the run. |
| `client/src/episode/playback.ts` (new) | `playback(state, event)`: a pure reducer from telling events to what the book shows: `waiting` until the first part, then steps (title, shown beats, the step's consequence), `retold` clearing the steps and counting the restart, `told` with the aftermath and reveal, `untold`. |
| `client/src/challenge/loadout.ts` (new) | Pure loadout rules for the form: who may step forward (walking), at most three and each once, a stance each, the item they hold carried or left, an item id once per threshold, one rite or none, at most two distinct customs; `canSetOut`, `toSetOutRequest`. The server stays the authority. |
| `client/src/art.ts` | New `pictureArt(pictureId)`: `crew.<id>`, `item.<id>` and `challenge.<id>.main` to the existing maps, anything else undefined; and `beatPictures(pictures, actorPortrait, plate)` applying the fallback: the actor's portrait, else the challenge plate. |
| `client/src/App.tsx` | Loads the catalogue and the current run, or offers "Begin a run"; shows the threshold spread, the telling or the run's end; a run loaded in phase `telling` follows its telling from the first event; on `told` offers "The road goes on". |
| `client/src/book/Spread.tsx` (new) | A plain two-page container, left and right page side by side; milestone 3 dresses it. |
| `client/src/challenge/ChallengePage.tsx`, `LoadoutPage.tsx` (new) | Left: the challenge plate, name, opening, signs, conditions, what the crew know. Right: up to three crew slots (member, stance, carry their item), rite, customs, Set out; problems from a 422 shown under it. Plain controls in M1; chips and pickers in M3. |
| `client/src/episode/EpisodePages.tsx` (new) | A step's beats in order, each with one or two pictures and its line, the step's consequence under them, then the epilogue, the debrief and the reveal. "The crew step up" while `waiting`; a short placard on `retold`. |
| `client/package.json` | The test script drops `--passWithNoTests` now that the client has tests. |

### Docs

| File | Change |
|------|--------|
| `CLAUDE.md` | The package list gains `run/` (the run engine: rolling a run, the night, applying an outcome, retries, storage); the dev block gains `ARBITER=rehearsal` for keyless play; "Whose data this system holds" stays "None yet". |
| `.context/development.md` | A "Playing locally" section: live against rehearsal, where runs are kept and how to start fresh (delete `server/runs/`), what a live run costs (about 1 cent for 8 thresholds at the bake-off's measure). Line 58's note on `--passWithNoTests` goes. |
| `.context/deployment.md` | One line: runs are files on the local disk, and Set out has no quota or spend cut-off; a deployed game needs a database store, the per-player quota and the spend cut-off first. |
| `.context/decisions/0016-…` to `0022-…`, `.context/decisions.md` | The stubs promoted at implementation. |

## Tests

Server, pytest, in the existing style (`server/tests/arbiter_support.py`'s fixture content and
scripted models; `asyncio_mode = auto`):

- **`test_arbiter_episode_stream.py`** (new, step 2; `first_beat_offset`'s tests move here from
  `test_arbiter_episode.py` unchanged): the same parts in the same order whatever the chunking
  (whole text, one character at a time, random cuts, a cut inside an escaped string); objects
  inside `judgement.turns` never reported as beats; braces and key names inside strings ignored;
  titles and closed turns reported; nothing reported from a truncated tail.
- **`test_arbiter_live_episode.py`** (new): `parts_of` gives a step, its beats and its end per
  turn. Step 2: over fixture episodes with dropped beats, a sixth beat, bad pictures and a
  misplaced id, the streamed `ShownPart`s equal `parts_of` of `enforce`'s result; each
  `StepEnded` carries the consequence `applied_consequences` gives that turn; a judgement with an
  invented fired cost or spent item publishes nothing, one with only an invented assessed piece
  still streams; a judgement with two turns, and a beat before the judgement, hold back; a beat
  that fails validation is skipped; turns past the third are ignored.
- **`test_arbiter_enforce.py`, `test_arbiter_consequences.py`, `test_arbiter_resolve.py`**:
  unchanged and green after the split, the regression net; plus one case with mixed repairs
  across two beats pinning the per-beat order; one where a sixth kept beat with an invented item
  is trimmed as `shape` and logs no `invented_reference`; one `clamp_judgement` and one
  `applied_from_judgement` case equal to their `Episode` forms; and `enforce_judgement`'s flag
  for a dropped fired cost, a dropped spent item and a dropped assessed piece.
- **`test_arbiter_encounter.py`** (where the setup's hook rules are tested today): `hook_subjects` gives every roster member with the trait, scar or
  wound, only forward carriers for an item, none for `nobody`.
- **`test_run_roll.py`** (new): the same seed gives the same run; `ROAD_LENGTH` distinct
  challenges and `ROAD_LENGTH <= len(shipped challenges)` on the real content; every rolled
  variant belongs to its slot; 1–2 conditions, at most one per family; at most two false rumours
  in a run, over many seeds; five distinct crew and eight distinct items held or spare; a road
  longer than the pool refused; `rng_for` streams for different places are independent (drawing
  more from one leaves another unchanged); every threshold of a rolled run assembles with
  `assemble_encounter` for a simple loadout.
- **`test_run_threshold.py`** (new): a member lost, not in the crew or listed twice is refused; an
  item the member does not hold, or the same item twice, refused; an id the content lost refused;
  weary members arrive weary in the roster; an item hook chosen only when its item is carried
  forward, a trait or wound hook only with its holder in the roster, the `nobody` hook otherwise;
  with two members meeting a hook the subject is one of them and fixed by the seed; the arbiter's
  own problems surface in the refusal.
- **`test_run_aftermath.py`** (new): a wound card added to its member; a member Lost by a second
  wound and by a grave `lost`, with their remaining item back among the spares and a gone item
  not; an item gone leaves its holder's hand; a spoil joins the spares, a second copy too; weary
  cleared; spend added; position advances; the run ends at fewer than three walking and at the
  road's end, the first winning when both hold; the record holds the enforced episode, the hook
  and its subject, and the applied consequences.
- **`test_run_telling.py`** (new, scripted models): a retryable transport error then success, with
  the pause between; an auth error and a missing key end at once as `Untold` with kind `error`;
  an `ArbiterFailure` retried; two inventions with a moved outcome retried, one kept, two unmoved
  kept; three failures give `Untold` with the summed spend; a timeout counts as a failed attempt
  with unreported cost; a failure after shown parts publishes `Retold` first; a held-back attempt
  publishes `parts_of` once kept.
- **`test_run_store.py`** (new): save then load gives the same state; `latest_open` skips ended
  runs and picks the latest `created`; a corrupt file raises `RunUnreadable`; an id like
  `../x` raises `RunNotFound` without touching the disk; a changed content hash logs a warning; a
  save leaves no temp file behind.
- **`test_api_views.py`** (new): status from lost, wounded, weary and fresh crew; phase from
  telling, ended and night.
- **`test_api_runs.py`** (new, `httpx.AsyncClient`, dependencies overridden with a temp
  `RunStore` and `Tellings` over the rehearsal arbiter with no pause): start, read, Set out, follow
  the SSE stream to `told`, and the run view advanced; replay from `Last-Event-ID`; 204 from a
  closed, fully read feed; Set out during a telling or after the end gives 409, an invalid
  loadout 422 with problems; a second start while a run is open gives 409; a malformed id gives
  404; an exception in `apply_resolution` ends the feed with `untold` and leaves the run file
  unchanged; no view or event of a rolled run contains, for a threshold not yet crossed, an
  unrolled or face-down variant id, a consequence's `when`, a rumour's truth or an unheld wound
  card.
- **`test_settings.py`**: `ARBITER`'s default and refusal.

Client, vitest:

- **`playback.test.ts`**: events build the steps in order; `retold` clears them; `told` and
  `untold` end the telling.
- **`loadout.test.ts`**: the three-member limit, distinct members, the stance requirement, an item
  once per threshold, at most two distinct customs, and the request built from the form.
- **`art.test.ts`**: `pictureArt` for each picture kind, and the fallback order of
  `beatPictures`.

No tests for view wording, copy, constants, CSS or docs.

## Out of Scope

- Accounts, the daily run quota, the bot check, the spend cut-off, a deploy, a database, CORS and
  the client-IP middleware: nothing here processes personal data.
- Meta-progression, unlocks, recruiting, barter, hearing rumours at a settlement, learning rites,
  swearing or forswearing customs, forage, track, holy places and road forks (questions 4, 6, 7).
- New content or art: the 8 draft challenges and the existing pictures only; mood, rite, custom
  and vignette pictures stay missing and are drawn as glyphs in M3.
- Any change to the arbiter's prompt, schema, consequence rules or the bake-off.
- The "no master key" build-time check from "Run variation" (queued in an earlier follow-up).
- Splitting `arbiter/encounter.py` and the fired-cost seam of `enforce.py` (earlier follow-ups);
  giving each effect one place in code has its own plan (Debt named).
- Mid-encounter intervention: full auto-battle watching stays as decided.

## Questions for the owner

Milestone 1 is built on these recommendations; M2 and M4 depend on the rest. Each is phrased as
what the player meets.

1. **The road's order.** The design draws 9 of 24 challenges per run; there are 8, and the road
   is 8 long. *Recommended:* every run walks all 8 in a random order, with no early, mid or late
   tiers until the pool is larger; a 15-road waits for 15 challenges.
2. **The starting crew.** *Decided by the owner (2026-11-25), changing the recommendation:* at
   the start of a run the player picks five of the ten, with an option to randomize the pick
   (drawn from the run's seed). Starting a run therefore takes the five chosen members; the pick
   page is plain in M1 and gets the book's look in M3.
3. **Starting items.** *Recommended:* each of the five carries one item, and the caravan carries
   three spares, all drawn at random from the sixteen. A member steps forward with the item they
   hold or with nothing; exchanging items is free at the night (M2) and on the Challenge page.
4. **Rites and customs.** Nothing in the first playable teaches a rite or swears a custom.
   *Recommended:* all six rites and all six customs are open from the start; before each
   threshold the player picks one rite or none and up to two customs, fresh each time.
5. **The first night.** *Recommended:* the run opens at a night before the first threshold, with
   its two jobs, so the first threshold can be scouted like the others.
6. **Camp actions.** *Recommended:* the jobs are Scout and Tend only; free are exchanging items
   and asking one member what they remember. No forage, track, barter, recruit, hearing rumours,
   learning rites or swearing customs, and no road forks.
7. **Camps and settlements.** *Recommended:* the camp after every third threshold but the last is
   a settlement with a good hearth (three jobs); every other camp is wild (two jobs); there are no
   holy places, so Tend always costs an item unless a good word from an earlier threshold waives
   it.
8. **What a Scout turns over.** *Recommended:* the player chooses which part of the next threshold
   (what it asks, what it forbids, or its own third part) to turn face-up, and reads its facts.
9. **How clues are found.** *Recommended:* once per night, free, the player asks one crew member
   what they remember; they tell one true clue about a part of the next threshold that is not
   face-up, chosen at random. The clue reads as a plain observation and does not say which part
   it speaks to.
10. **Rumours.** *Recommended:* before most thresholds (about three in four) the crew have heard
    one rumour about it, otherwise none; over a run up to two rumours are false; the book never
    marks which.
11. **The run-tied hook.** *Recommended:* the threshold "knows" one crew member, by a trait or
    scar, a wound they carry, or an item carried forward; chosen at Set out among all who still
    walk (the item only among those sent), so the story may call back to someone waiting in camp.
    It is not shown before, and the reveal names it and the member.
12. **The reveal after each threshold.** *Recommended:* after the epilogue the book turns the
    threshold's three parts face-up (their facts), names the hook, and gives up to three lines on
    what decided it; never a grade, and no verdict per piece.
13. **Jobs gained and lost.** *Recommended:* a consequence that gives or takes a job changes the
    next night only, and a night never has fewer than one job.
14. **A free scouted part as a consequence.** *Recommended:* it turns a random face-down part of
    the next threshold face-up.
15. **A lost member's item.** *Recommended:* unless it left in the encounter, it goes back to the
    caravan's spares (built in M1).
16. **When the judge fails mid-story.** *Recommended:* the book shows a placard ("The teller loses
    the thread, and begins again") and the story restarts from its first step; after three failed
    tellings the threshold is not crossed: nothing is gained or lost, the loadout stays as set,
    and the player may Set out again.
17. **The wait before the first beat** (about 9 s, up to about 11 s). *Recommended:* a fixed page
    shows the committed pieces stepping up under the challenge's opening, with no generated text;
    beats then fill the step's spread as they arrive, and the player turns to the next step with
    Read on.
18. **The end of the run.** *Recommended:* the run ends when fewer than three can walk or the last
    threshold is crossed. The end spread says which (the city reached before the gates close, or
    the road ending at a named threshold), shows the crew who still walk and those who stayed
    behind, each with a fixed line, and the road with each threshold's gains and losses; no score;
    then "Set out again".
19. **Who stayed behind.** No departure lines or pictures exist. *Recommended:* one shared line
    until they do, "<Name> stayed behind at <threshold>", never a death.
20. **One run at a time.** *Recommended:* closing the browser keeps the run; "Begin a new run"
    asks first and ends the open one (M4; until then a new run starts only once the open one has
    ended).
21. **Taking a job back.** *Recommended:* a job takes effect as soon as it is given: a Scout's part
    turns face-up at once, a Tend's wound becomes a scar at once, and neither can be undone; Set
    out ends the night.
22. **A spoil the caravan already holds.** *Recommended:* it is kept as a second one; only one of
    the same kind can be carried forward at a threshold.

## Debt named

- **Each effect's handling is spread** over `Encounter.targets_for`, the prompt's `_falls_on`,
  `PickStanding`, `inventory.items_gone` and now `run/aftermath.py`. The build follow-up asked for
  one place per effect "before the run engine lands" (now an item in the -pm repo's `backlog/code.md`, "Each consequence effect is handled in one place"),
  so naming it again is not enough: a dedicated refactor plan gives each effect one place in
  code, and runs before M2, whose night is the second run-side reader of the scout, job and
  Tend effects. This plan is the wrong vehicle: the run engine's handling is a different job
  (after the encounter, not within it), and the refactor may reach the prompt's `_falls_on`,
  which this plan keeps unchanged so the bake-off stays valid.
- **`arbiter/enforce.py`'s fired-cost checks** remain the seam the round-4 follow-up proposed.
