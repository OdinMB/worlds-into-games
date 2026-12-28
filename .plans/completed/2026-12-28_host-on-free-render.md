---
plan-id: host-on-free-render
title: Host on Render's free plan - runs in the shared Postgres, one run per browser, a client that wakes the backend
status: implemented
created: 2026-12-28
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: [cost]
decisions:
  - ref: .context/decisions/0046-production-runs-in-one-postgres-table.md
  - ref: .context/decisions/0047-store-calls-in-threads-under-a-run-lock.md
  - ref: .context/decisions/0048-run-reached-only-by-its-random-id.md
  - ref: .context/decisions/0049-catalogue-ships-with-the-client.md
  - ref: .context/decisions/0050-client-wakes-the-server-and-never-resends.md
  - ref: .context/decisions/0051-set-out-names-its-threshold.md
type: feature
complexity: complex
---

# Host on Render's free plan

Archived on 2026-12-28.

Confirmed by Odin Mühlenbein on 2026-12-28: every decision this plan states. The storage ceiling
(under "Approach") is Odin Mühlenbein's own decision of the same day; its number and mechanics are
the agent's.

**As built**, where it differs from what follows. All of it is the agent's, made after the
confirmation above:

- `MAX_RUNS` is 5,000; the measurement is in ADR-0046.
- Set out carries the threshold the page shows (`?position=`), and the server refuses it with a 409
  when the run has gone on from there. Without it, pressing again on a page that never heard its
  Set out was taken, or in a second tab, told and paid for a threshold the player had not seen
  (ADR-0051).
- A page forgets the stored run only where it is the one it shows, so that a second tab cannot
  delete or overwrite the first one's.
- A 404 on an action is settled like a 409: the run is read again, and the crew pick opens.
- The crew cannot be changed while the five sent wait for the server.
- More client modules than listed: `api/reread.ts` (what a run read again says), `api/settle.ts`
  (what became of a failed action), `api/pause.ts`, and `challenge/useLoadout.ts`, moved out of
  `useRun`.
- Store calls go through `in_thread` (`api/store_calls.py`), not bare `asyncio.to_thread`: a
  cancelled request waits for its save before it lets go of the run's lock.
- The schema is looked up before it is created: `CREATE SCHEMA IF NOT EXISTS` fails for a login that
  may create none, even where the schema exists.
- A `DATABASE_URL` whose password holds a bare `%`, `@` or `/` is refused at the start, since
  libpq's own errors would quote a piece of it.
- The log prints no variable values in tracebacks, and `psycopg` only from WARNING up.
- `close()` also ends a telling cancelled before its first step, which would never leave by itself.
- How a telling ends is `api/telling_end.py`, not `Tellings._finish`; a crossing whose save fails is
  saved once more before it is given up. What the book shows is `client/src/book/bookData.ts`.
- A statement is given up after 10 seconds, and the pool stops an attempt to reconnect after 30, so
  that a request can start a new one.

## Problem

The game cannot be hosted as it stands. Runs are files on a disk that Render's free instance loses
at every sleep, `GET /api/runs/current` gives every visitor the same run, and the client draws
nothing until the backend answers, which takes about a minute after a sleep.

## Settled by the owner (2026-12-28)

1. Runs go into the shared Postgres on Render, by the `render-side-project` conventions. The
   backend is on the free plan.
2. Each browser has its own run, remembered by its random id. No route hands out another's run.
3. The page starts waking the backend as soon as the site loads and says nothing about it there.
   The crew pick is usable at once; if the backend is not ready, it shows a note and blocks *Set
   out with these five* until it is, without a reload.

The request for this plan also asked for a light keep-alive while a run is open. Everything else
below is the agent's choice.

## Approach

**Store (ADR-0046).** `RunStore` becomes a two-method protocol (`save`, `load`), with today's class
as `FileRunStore` and a new `PostgresRunStore`. The run stays one whole JSON document: nothing
queries inside it, and every action replaces it. The column is `json`, not `jsonb`: `jsonb` rejects
the escape `\u0000`, which a model could write, and a paid telling would then fail to save. Driver:
`psycopg` 3 with its pool, as in the owner's other FastAPI project, but without SQLAlchemy or
Alembic. One table needs neither: the store runs `CREATE SCHEMA/TABLE IF NOT EXISTS` when it opens.
The first change to the table's shape brings a migration table. *Rejected:* Postgres everywhere
(tests, the harness and a quick local start would need a database); SQLite (same lost disk).

**Pruning.** On opening, the Postgres store deletes runs not saved for 90 days. A free instance
starts afresh after every sleep, so this needs no scheduler. Files are never pruned.

**Storage ceiling (the owner's decision, 2026-12-28; part of ADR-0046).** The Postgres store holds
at most a fixed number of runs, so that a flood of runs cannot fill the instance the owner's other
projects share. At the ceiling a *new* run is refused; runs already stored go on being saved and
read. It needs nothing about the visitor and is no per-visitor quota.

- `MAX_RUNS`, a constant in `postgres_store.py`. Measure the stored size of a run played to its end
  on the rehearsal judge, allow for longer live prose, and choose a round number that keeps the
  whole table under about 250 MB. State the measurement in the ADR.
- Saving an id not yet stored checks the count and inserts in one statement, and raises a new
  `StoreFull` (in `store.py`) when full. A slight overshoot from simultaneous starts is accepted.
  An update never counts.
- `start_run` answers 503 with JSON words the crew pick shows on its slip: *Too many caravans are on
  the road. Try again another day.* The server logs a warning, so the owner can see it.
- Room returns through the 90-day pruning, or by the owner deleting rows; `.context/deployment.md`
  says how to look and what to run.
- Tests: with a small ceiling, a new run is refused, a stored one still saves, and room made by
  deleting lets a new one in; the route's 503 carries the words; the client shows them and does not
  treat the answer as an unreachable server.

**Concurrency (ADR-0047).** Stores stay synchronous and are called with `asyncio.to_thread`. Today
"check, act, save" is atomic because nothing awaits in between; now it awaits, so each run gets a
lock. *Rejected:* calling the database on the event loop (a slow database would freeze every stream
for up to the connection timeout); async psycopg (does not run on Windows' default event loop, and
would make every test and harness call async).

During a deploy the old and new process briefly overlap and do not share locks. The last save wins.
That is accepted: it needs a player acting on a run in the seconds a deploy swaps processes.

**Run ids (ADR-0048).** With `current` gone, the rule "a run is open; end it first" goes too, since
it was global. The id is a `uuid4` and is the only key to a run.

**Catalogue (ADR-0049).** *Rejected:* fetching it at build time (the build would need the backend
awake); reading the YAML in Vite (`server/` is outside the static site's `rootDir`, and it would
repeat the server's projection in JavaScript). `CLAUDE.md` says never to commit generated files;
this plan adds this one file as a named exception, which the owner approved on 2026-12-28. `GET /api/content`
stays for the harness.

**Waking (ADR-0050).** The server counts as awake for 14 minutes after its last answer (Render
sleeps after 15 without a request). Within that window a request goes straight out. Outside it, the
request first waits for `{"status":"ok"}`, so an action is not sent to a server known to be asleep.
What remains is a request whose answer is lost midway (a restart, a dropped connection). Then the
client wakes the server and reads the run again:

- the action was taken: show the run as it now stands;
- it was not: say *That did not reach the caravan. Try it again.*

*Rejected:* resending automatically, which could pay for a telling twice.

**A telling lost to a restart.** The run is back before its threshold, so the client feeds its own
playback the existing `untold` event. The reader gets the page the book already has for this (*The
teller could not tell this threshold. Nothing was gained or lost.*, *Set out again*), with the
loadout kept.

**What the player reads** (style kit voice):

| Where | Words |
|---|---|
| Crew pick, note beside Set out | *The camels are still being loaded. Choose your five; the road opens in a minute or so.* |
| Crew pick, tip on the blocked Set out with five picked | *Wait until the camels are loaded* |
| Returning with a remembered run | *Opening the book…*, then under it *The caravan is slow to stir. This can take a minute.* |
| In the book, an action waiting on a sleeping server (existing slip) | *The caravan is slow to stir. This can take a minute.* |
| An action that was not taken (existing slip) | *That did not reach the caravan. Try it again.* |
| Crew pick, when a remembered run cannot be opened (existing slip) | *The book could not find your place on the road. Choose a new crew, or reload the page to look again.* |

Waiting notes appear only after one second, so an awake server never flashes them.

**Behaviour change.** A finished run is remembered until *Set out again*, so a reload shows its end
and its History again. Today a reload goes to the crew pick.

## Changes

### 1. Server: stores, settings, blueprint

| File | Change |
|---|---|
| `server/src/narrative_rogue/run/store.py` | Keeps `RunNotFound`, `RunUnreadable`, `is_run_id`. `RunStore` becomes a `Protocol` with `save(state)` and `load(run_id)`. New `parse_run(text, source, content_hash)`: validates (`RunUnreadable` on failure) and logs the other-content warning, for both stores. |
| `server/src/narrative_rogue/run/file_store.py` (new) | `FileRunStore`: today's class, moved. |
| `server/src/narrative_rogue/run/postgres_store.py` (new) | `PostgresRunStore(url, *, schema, pool_size, content_hash=None)`, a context manager. |
| `server/src/narrative_rogue/settings.py` | `database_url` (`repr=False`), `db_schema` (default `narrative_rogue`; must match `[a-z][a-z0-9_]*`), `db_pool_size` (default 3; positive whole number). `ENVIRONMENT=production` without `DATABASE_URL` raises `ValueError`, as the stand-in arbiters do. The `RUNS_DIR` comment no longer says a host sets it. |
| `server/src/narrative_rogue/api/app.py` | A context manager `_run_store(settings, content_hash)` yields the Postgres store when `database_url` is set, else the file store; the lifespan runs inside it, so the store closes after the tellings. |
| `server/pyproject.toml`, `requirements.txt`, `requirements-dev.txt` | `psycopg[binary,pool]>=3.2`, recompiled as `.context/development.md` says. |
| `render.yaml` | `DATABASE_URL` (`sync: false`), `DB_SCHEMA` `narrative_rogue`, `DB_POOL_SIZE` `"3"`. `RUNS_DIR` goes. Header comment follows. `plan: free` stays, now as the owner's choice. |
| `server/env.example` | The three settings; `DATABASE_URL` empty, with "leave unset to keep runs in files; never the production address". The `RUNS_DIR` text says development only. |
| `server/tests/test_render_blueprint.py` | A credential-free placeholder `DATABASE_URL` in `MINIMAL`; `RUNS_DIR` in `NOT_IN_BLUEPRINT` (development only); `DB_POOL_SIZE` in `WHOLE_NUMBER_SETTINGS`; the docstring's "none does yet" follows. |
| `docker-compose.yml` (new) | `postgres:17.11` for tests only: bound to `127.0.0.1:5434`, `trust` authentication, data on `tmpfs`, database `narrative_rogue_test`. No credential in the file. |
| `harness/roads.py`, `server/tests/conftest.py`, `server/tests/test_api_startup.py` | Construct `FileRunStore`. The harness comment "the game keeps one open run" goes. |

- `file_store.py`: *Responsibility:* a run as one file. *Exports:* `FileRunStore`.
- `postgres_store.py`: *Responsibility:* a run as one row. *Exports:* `PostgresRunStore`, `KEPT_DAYS`.

`PostgresRunStore` in detail:

- `ConnectionPool(min_size=1, max_size=pool_size, open=False, timeout=10, check=ConnectionPool.check_connection)`
  with connection arguments `connect_timeout=5` and `options=-csearch_path=<schema>`.
- `__enter__` opens the pool and waits up to 30 s (a database that cannot be reached stops the
  start), creates schema and table, then prunes and logs the count. `__exit__` closes the pool. If
  a step after opening fails, the pool is closed before the error leaves.
- Table: `runs(id text primary key, state json not null, saved_at timestamptz not null default now())`.
  The schema name goes in through `psycopg.sql.Identifier`.
- `save` is one `INSERT … ON CONFLICT (id) DO UPDATE` that also sets `saved_at = now()`.
- `load` checks `is_run_id` first, then selects `state::text` and calls `parse_run`.

### 2. Server: routes and tellings

| File | Change |
|---|---|
| `server/src/narrative_rogue/api/runs.py` | `current_run` and `_open_run` go, and `start_run`'s 409 with them (and `latest_open` in the store). `_load`, `_load_current`, `_load_open` and `_act` become async. Every route that loads a run does so inside `async with tellings.hold(run_id)`, up to and including its save and its `is_running` check. The module docstring follows. |
| `server/src/narrative_rogue/api/tellings.py` | New `hold(run_id) -> asyncio.Lock`, one per run, in a `WeakValueDictionary`. `_carry` splits in two, below. All store calls go through `asyncio.to_thread`. |

`_carry` and shutdown:

- `_carry` runs `tell` outside the hold. When `tell` returns or raises, it marks the run as
  finishing, with no await in between, and calls `_finish`.
- `_finish` takes the hold, then applies, saves and publishes, with today's fallbacks
  (`_after_failure`, `_last_saved`). The lock is not re-entrant, so they must not take it again.
- An outer `finally` in `_carry` closes the feed and leaves `_tasks`, also when cancelled during
  `tell`. Nothing may await between releasing the hold and leaving `_tasks`: a request that waited
  for the hold must find `is_running` false.
- `close()` cancels only tasks that are still telling, then waits for all of them. A telling already
  paid for is saved before the store closes.

Reads need the hold too. Without it, `read_run` can load the old state, wait, and then see the
telling finished, showing the run before a threshold it has crossed.

### 3. Catalogue in the client

| File | Change |
|---|---|
| `scripts/write_catalogue.py` (new) | Writes `catalogue_view(load_content(DEFAULT_SETTING_DIR))` as indented UTF-8 JSON to `client/src/api/catalogue.json`. *Responsibility:* that file. |
| `client/src/api/catalogue.json` (new, generated) | The catalogue. |
| `client/src/api/catalogue.ts` (new) | `export const catalogue: Catalogue = json`, so the type check also holds the file to `types.ts`. |

### 4. Client: waking and requests

| File | Change |
|---|---|
| `client/src/api/awake.ts` (new) | *Responsibility:* whether the server answers, and waking it. *Exports:* `wake`, `ping`, `heard`, `lost`, `sinceHeard`, `useServer`. |
| `client/src/api/keepAwake.ts` (new) | *Responsibility:* when an open run keeps the server up. *Exports:* `keepAwake(): () => void`. |
| `client/src/api/client.ts` | `call` awaits `wake()`, sends with a 30 s timeout and `cache: 'no-store'`, and sorts the answer (below). `getCatalogue` and `currentRun` go; `getRun` becomes `readRun`; `getPast` uses `call`. `followTelling` takes the last event id already seen, skips events up to it, and passes each event's id on. |
| `client/src/main.tsx` | `void wake()` before the first render. A later overview page gets this for free, or calls the same function from its own entry. |

`awake.ts`:

- State `'ready' | 'asking' | 'waking'`, read with `useSyncExternalStore`; it starts at `'asking'`,
  and `'asking'` becomes `'waking'` after one second.
- `wake()` resolves at once if the server answered less than 14 minutes ago (`Date.now()`, which
  keeps counting while a laptop sleeps). Otherwise all callers share one polling loop.
- An attempt is `GET /api/health` with a 10 s timeout. It succeeds only on parsed JSON with
  `status === 'ok'`. An HTML page, an error or a timeout is a failed attempt. Pauses between
  attempts grow 2, 3, 5, then 10 s, without an end.
- `heard()` records an answer and sets `'ready'`. `lost()` forgets the last answer and starts
  `wake()`. `ping()` asks once regardless of the window, and calls `lost()` on failure.

`call` sorts answers by whether the body is JSON, since only the app answers in JSON:

- JSON and ok: `heard()`, return it.
- JSON and not ok: `heard()`, throw `Refused` with the server's words and its status.
- Anything else (network error, timeout, HTML, a plain-text 500): `lost()`, throw the new
  `Unreachable`, whose message is *That did not reach the caravan. Try it again.*

The status-line fallback in `problemsOf` then only serves JSON without `problems` or `detail`.

`readRun(id)` returns null when the run is over for this browser: the app's own 404, or a run ended
as `left`. Any other `Refused` (409 lost content, 500 unreadable) and `Unreachable` are thrown. A
proxy's HTML 404 therefore never makes a browser forget its run.

`keepAwake()` checks every minute, and on `visibilitychange`, `pointerdown` and `keydown`. It pings
when the page is visible, the last touch was under 30 minutes ago, and the last answer is over 10
minutes old. Starting it, and the page becoming visible, count as a touch, so coming back also
starts waking the server. It returns a function that removes the timer and listeners.

### 5. Client: the run

| File | Change |
|---|---|
| `client/src/storage.ts` (new) | `readStored(key)` and `writeStored(key, value \| null)`: guarded `localStorage`, moved out of `pace.ts`. |
| `client/src/settings/pace.ts` | Uses it; behaviour unchanged. |
| `client/src/api/ownRun.ts` (new) | `ownRun()`, `keepRun(id)`, `forgetRun()` under `salt-caravan.run`; anything but 32 hex digits reads as null. *Responsibility:* which run is this browser's. |
| `client/src/api/reopen.ts` (new) | `reopen(id)`: `readRun`, tried up to three times, 3 s apart, on `Unreachable`; then it throws. Each try first waits for a healthy server, so a slow wake is not a failure, but a server that is up and cannot read the run is. *Responsibility:* getting the browser's run back. |
| `client/src/api/useTelling.ts` (new) | Moved out of `useRun`: the playback, following the stream, and what happens when it closes for good. *Exports:* `useTelling`. |
| `client/src/api/useRun.ts` | Keeps opening, actions, problems and the loadout. `failure` leaves its result: nothing is fatal any more. |
| `client/src/App.tsx` | The "will not open" branch goes. While `data` is null: *Opening the book…*, and the second line when `useServer()` is `'waking'`, in one `role="status"`. |
| `client/src/history/usePast.ts` | Comment only: a re-reading now waits for the server under *The pages are turning…*. |

`useRun`:

- **Opening.** With no remembered id the run is null at once and the crew pick draws without a
  request. With one, `reopen(id)`. A run opens the book. Null forgets the id and shows the crew
  pick. A thrown error shows the crew pick with the "could not find your place" line and **keeps**
  the id, so a repaired server or a rolled-back release gives the run back on a reload. Beginning a
  new run overwrites it.
- **Remembering.** The id is kept when a run is shown, and forgotten on *Set out again* at the end,
  after *Begin a new run*, and on null.
- **A failed action.** A 422 and any refusal but a 409 show the server's words, as today. On
  `Unreachable` or a 409 the client calls `readRun` once and shows the run if it changed.
  - The action counts as taken if, for Set out, the run is now telling or past that threshold; for
    any other action, only after `Unreachable` and if the run changed (compared as JSON).
  - If not taken, or if that read fails too, the error's words stay on the slip.
  - With no run open (`begin`) the words are shown; a run started but never heard of is pruned.
- **The slip.** While `busy`, a run is open and the server is `'waking'`, `problems` holds the
  waiting line.
- **Keep-alive.** `keepAwake()` runs while the run is open, reading included, and stops at its end.

`useTelling`, when the stream closes for good, calls `reopen(id)`:

- still telling: after 1 s, follow again, keeping the playback and skipping events already seen, so
  the reader's page does not move;
- on the road at the same position: feed the playback `untold` (failure `'lost'`) with that run
  after it;
- past the threshold or ended: follow once more, since the server may still hold the story; if that
  closes without a new event, show the run, whose History holds the crossing;
- null or an error: the crew pick, as on opening.

### 6. Client: the crew pick

| File | Change |
|---|---|
| `client/src/start/CrewPickPage.tsx` | Reads `useServer()`. `why`: how many are left to pick first, else the waiting tip unless `'ready'`. The note stands left of Set out in the `.begin` row, in a `role="status"` that is always mounted, filled only while `'waking'`. |
| `client/src/start/crewPick.css` | The note's look: short reading size, italic, `mid`, at least 13px. |

Check the page at 844x390, 1280x720 and 1440x900 with the server stopped: the note must cover
neither the slots nor Set out.

### 7. Documents

| File | Change |
|---|---|
| `.context/deployment.md` | The database (below), the free plan and how the client lives with it, and the first-deploy checks below. The passages on files and on choosing a plan go. |
| `.context/development.md` | Runs per browser, the catalogue script, `docker compose up -d` and `TEST_DATABASE_URL`, `FileRunStore`. |
| `CLAUDE.md` | Whose data: `localStorage` also holds the run's random id, and runs are stored in Postgres with no identifier of a person. Stack, the `run/` line, `scripts` added to the ruff command, and the generated-file exception with its command. |
| `concept/decisions.md` | A new entry for the owner's three decisions of 2026-12-28 and the behaviour change; "First playable" loses "local" by a dated strike; "Book structure" gains a pointer to the new entry. |
| `.claude/skills/narrative-rogue-style/SKILL.md` | Crew pick: the note and the tip. The opening lines and the slip's new lines. |
| `.context/decisions/` and its index | The five stubs, promoted. ADR-0016 stays accepted: its seed rules and its file form still hold in development. |

For `.context/deployment.md`: database, login and schema are all `narrative_rogue`; connection limit
10 (twice the pool of 3, plus headroom); joined: TBD; sensitivity: no personal data, for the owner to
confirm in his words. The SQL and the isolation check stay in `render-side-project`; the owner runs
them.

First-deploy checks to list there:

- After 15 idle minutes, open the site: what `/api/health` returns through the rewrite while waking,
  and how long waking takes.
- Beats arrive one by one through the rewrite. If the rewrite holds the stream back until it ends,
  the first beat comes late, and the client must follow tellings on the backend's own address.
- `/api/health` is never served from the CDN's cache.
- `autoDeployTrigger: checksPass` with no CI: the owner's best-detour blueprint notes that nothing
  deploys without checks.

## Order

Each step is one commit that leaves the tests green.

1. The catalogue file, its script and test (section 3).
2. One run per browser and the waking client (sections 4 to 6), with the server's `current` route,
   `_open_run`, `latest_open` and the one-open-run rule removed in the same commit.
3. Stores, settings and blueprint (section 1). The commit message says that `psycopg` sends the
   database credential, only to the owner's own Postgres and to no third party.
4. Locks, worker threads and shutdown (the rest of section 2). Nothing deploys before this.
5. Documents and ADRs (section 7).

## Tests

Server (`server/tests/`):

- `test_run_store.py`: save, load, replace, missing, bad id, unreadable and other-content warning,
  run against both stores. The Postgres half needs `TEST_DATABASE_URL`, refuses a database whose
  name does not end in `_test`, uses a schema of its own per test and drops it, and skips with a
  reason when the variable is unset. File-only cases stay file-only; the `latest_open` tests go.
- Postgres only: a second open keeps the runs; opening deletes a run 91 days old and keeps one 89
  days old; an episode line holding `\u0000` survives a save and load.
- `test_api_startup.py`: a `database_url` picks the Postgres store (replaced by a fake).
- `test_settings.py`: production without `DATABASE_URL` is refused; a bad pool size or schema name is
  refused; the address is not in `repr`. Existing production cases get a placeholder address.
- `test_api_runs.py`: two runs can be open at once, each read by its id; `/api/runs/current` is 404;
  with a store slowed in its thread, two exchanges sent together both hold, two Set outs sent
  together start one telling (202 and 409), and a read that waits out the end of a telling shows the
  run after it; `/api/health` answers while a load is stuck; `close()` during a slowed save keeps
  the crossing, and during `tell` closes the feed. The tests of `current` go.
- `test_catalogue_file.py` (new): the committed file equals the view; the failure names the command.

**Step 3 is not committed until the Postgres tests have run and passed against the compose
database.** If Docker is not available, stop there and tell the owner.

Client:

- `awake.test.ts`: an HTML 200, an error and a timeout do not count as ready; one loop for many
  callers; no request inside 14 minutes, a poll after; `'waking'` only after a second.
- `keepAwake.test.ts`: pings after 10 minutes; not when hidden, nor after 30 idle minutes; the next
  touch wakes; nothing after stop.
- `client.test.ts`: the three kinds of answer; `readRun` is null for the app's 404 and a `left` run,
  and throws for a 409, a JSON 500 and a proxy's 404; `followTelling` skips events already seen. The
  three existing cases with a non-JSON body (a 409 *busy*, a plain 500, `getPast` with an HTML 500)
  now expect `Unreachable`; the others get a JSON content type.
- `ownRun.test.ts`: keeps, forgets, ignores a malformed id, survives storage that throws.
- `useRun.test.ts`: no remembered run draws the crew pick without a request; a gone run is
  forgotten; one that cannot be read three times gives the crew pick and keeps the id; a Set out
  whose answer was lost but was taken shows the telling and is sent once; one that was not taken
  says so and keeps the loadout; a 422 keeps its words without a second request; the waiting line
  shows on the slip.
- `useTelling.test.ts` (new): each of the four outcomes when the stream closes.
- `CrewPickPage.test.tsx` (new): five picked and the server not ready blocks the start; once ready,
  the note goes and the start works in the same page.

No tests for wording, `render.yaml` values or CSS.

## Out of Scope

- The overview page, sound, the deploy itself, CI, quotas, meta-progression.
- A limit per visitor. The total ceiling protects the shared instance; a flood can still keep new
  players out until room is made.
- Carrying on a telling across a restart, and sharing a run between browsers.
- Calling the backend's own address, unless the first deploy shows the rewrite holds streams back.
