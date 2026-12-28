---
plan-id: separate-world-from-engine
title: A setting becomes a folder of files the engine reads, the owner gets ntfy alerts, and OpenAI is told to store nothing
status: implemented
created: 2026-12-28
author: claude-code (AI)
repo: OdinMB/narrative-rogue
themes: [handover]
decisions:
  - ref: .context/decisions/0052-a-setting-is-one-folder-chosen-by-name.md
  - ref: .context/decisions/0053-an-encounter-carries-its-setting.md
  - ref: .context/decisions/0054-owner-alerts-through-ntfy.md
type: refactor
complexity: complex
---

# Separate the world from the engine, owner alerts, and no storage at OpenAI

Archived on 2026-12-28.

No person has reviewed this plan's decisions yet; what waits for the owner is in
`.plans/2026-12-28_overnight-followup.md`.

**As built**, where it differs from what follows, all of it the agent's:

- The files' readers are in `content/reading.py`, and `extend_path` moved to `content/problems.py`,
  so that `loader.py` and `setting.py` do not import each other. The example is turned into the
  arbiter's models in `arbiter/worked_example.py`, which also refuses one whose consequences name a
  wound card or an item it does not hold.
- `setting_dir` came with the commit that chooses a setting, not with the loader's.
- `carried_things` takes single lower-case words only, and an empty file is a problem of its own.
- The server's start reports what a setting lacks and what is wrong with its example together.
- One place reports how a telling ended, `Tellings._finish`, by what `end_telling` returns: whether
  the player was told. A story saved only at the second attempt was told. An end that cannot be shown
  at all is logged and counts as a failure.
- The alerts' table has a time limit per statement only, which covers waiting for a row too. The
  store's connections are dropped when the database falls silent for about 10 seconds.
- `httpcore2`, which the OpenAI SDK sends with, logs from WARNING up as `httpcore` does.
- The start logs which setting is played, and says when nobody is alerted.
- The routes' alerts are tested in `test_api_alerts.py`, and the ferry's list leaves out "dagger", not
  "needle".

## Problem

- **The world is partly in Python.** The overview page will show a setting as a folder: how the world
  works, how the AI judges, and its people, places and things. Today the world's laws, part of the
  judging rules, the worked example, the words for carried things and some desert wording are in
  `arbiter/`, and no other folder can be chosen.
- **The owner hears nothing** when stories fail, when the store is full, or when someone plays.
- **No call sends `store: false`.** `get_chat_model` leaves LangChain's `store` at None, so OpenAI's
  own default applies, while the planned privacy page says that inputs are kept for abuse detection
  only.

## Settled by the owner (2026-12-28)

1. Engine and world data are to be separated sufficiently now. The page names `world.md`,
   `guidance.md`, `crew.yaml`, `challenges/`, `items.yaml`, `rites.yaml` and `wounds.yaml`.
2. ntfy alerts "for failures, but also for people starting the game".
3. Privacy page: OpenAI keeps inputs only for abuse detection.

From the coordinator's brief, also fixed: Salt Caravan's prompt stays byte for byte the same; the
bake-off's grader keeps one source with the arbiter; the alerts are a started run, tellings failing
repeatedly and the full store; an alert never delays or breaks a request.

Everything else here is the agent's choice.

## Assumptions about work under way

- `.plans/host-on-free-render.md` is finished and committed as the working tree stood on 2026-12-28.
  This plan builds on its `PostgresRunStore`, `store_calls.in_thread`, `Tellings._finish`, the 503 on
  `StoreFull`, and `scripts/write_catalogue.py`. **Start only once that work is committed.**
- `.plans/overview-page-and-audio.md` changes only the client, `render.yaml`'s static site and
  documents. Both plans touch `test_render_blueprint.py`, `CLAUDE.md`, `README.md`,
  `.context/deployment.md`, `.context/development.md`, `concept/decisions.md` and the ADR index. Run
  them one after the other.
- Its two open questions are answered here: the files exist under the names it lists, and no alert
  carries a run id, an address or a choice.

## Approach

### What is setting, what is engine

The test for each piece: would someone writing another world have to change it?

| Piece | Verdict |
|---|---|
| World's laws; who the player is; stance and speech rules; what the crew can reach; the story's voice | Setting, `world.md` and `guidance.md` |
| "caravan", "a salt caravan's crew", "a gift, a toll, salt on credit", the nouns a walker can carry, the words for a full store | Setting, `setting.yaml` |
| The worked example (the Thirsty Cairn) | Setting, `example.yaml` |
| All rules that state what the server enforces or how the output fits together | Engine, `prompt.py` |
| Neutral illustrations in engine rules and the schema (iron laid on a door, counting aloud, "his knife", water poured) | Engine: they read right in any world |
| Five crew, eight thresholds, a rest every third, three turns, three forward, two items, two wounds, three variants, start with two rites and customs | Genre, constants in code |
| Kinds of challenge, effects, condition families, rest action kinds | Genre, closed lists in code |
| Internal value `falls_on == "caravan"` and the correction text that quotes it | Engine's own word, never sent to a model or a player |
| `evals/data/cases/`, the tables in `evals/crossings.py`, the sample pages of `evals/samples.py` | Salt Caravan's measurement, not part of a setting |
| The server's API title, "Salt Caravan" | Stays: the owner's firm decision on the game's name (`concept/decisions.md`) |

*Rejected:* making the counts configurable per setting. Nobody has asked for a road of twelve, the
client draws for these numbers, and each would need its own checks.

### The files (ADR-0052)

In `server/src/narrative_rogue/content/data/salt_caravan/`, beside the YAML files that stay. Every
text is stripped of its outer blank lines and otherwise sent as written, so lines are not wrapped.

**`world.md`** is today's `WORLD`.

**`guidance.md`** has an introduction and four sections. The introduction, everything before the
first `## `, is for people and is never sent: what the file does, that the wording is a draft the
owner has not settled, and why Watch, spoken wants and a place's fixtures have rules (from the
history comment above `JUDGING_RULES`). The four headings are fixed and all required:

| Heading | Holds today's | Goes to |
|---|---|---|
| `## Who the player is` | "The player is the master of a salt caravan on a desert road of thresholds." | `<role>`, after its first sentence |
| `## How this world judges` | the four rules in `JUDGING_RULES` from "A stance by itself never asks leave" to "A cost never shuts out a guest already in the light" | the same place between the engine's rules |
| `## What the crew have` | "The cargo, the caravan's stores … a door, a fire." | the rule "The crew have only what the forward members carry…", after its first sentence |
| `## How the story sounds` | "Write plain, concrete lines in the voice of a story told at a caravan's fire." | the same rule in `<story>` |

The second section is a list, one line per rule, each starting `- `. The others are one paragraph on
one line.

**`setting.yaml`** holds words for the engine's own sentences, with a comment on each:

| Key | Salt Caravan's | Goes to |
|---|---|---|
| `company` | `caravan` | `_falls_on` ("the caravan; its target is null"); `<ids_and_pictures>` ("`crew` for the caravan as a whole"); the 409 "the caravan has gone on from here" |
| `crew` | `a salt caravan's crew` | the grader's `<role>`, opening a sentence: upper-case the first letter only, not `str.capitalize()` |
| `given` | `a gift, a toll, salt on credit` | the rule on what is spent on the ask |
| `store_full` | "Too many caravans are on the road. Try again another day." | the 503 |
| `carried_things` | today's `CARRIED_THINGS` | `held_things.py` |

**`example.yaml`** holds `encounter:` and `episode:`, today's `EXAMPLE_ENCOUNTER` and
`EXAMPLE_EPISODE`. It is optional: without it the prompt has no `<example>` section and the server
logs a warning, since judgement is then likely worse. A new world can be tried before one is written.

*Rejected:*
- **All judging rules in `guidance.md`.** Someone writing a world could then delete a rule the server
  enforces, and episodes would be repaired or dropped without anyone seeing why.
- **A template language** with the whole prompt in the folder: the same risk, plus placeholders to
  learn.
- **The example built from a normal challenge file:** its ids must not be in the game's content.

### One leftover, on purpose

Two field descriptions in the output schema (`TurnJudgement.target`, `Beat.actor`) say "the caravan".
The schema is static (ADR-0001) and part of the prompt that must not change. Another world would send
these two words; its own word stands beside them in the system prompt and in the consequence list.
The fix is to write "the crew as a whole" in both, at the next prompt change that a paid bake-off
measures anyway. *Rejected:* a schema class built per setting, which is much machinery for two words.

### How the setting reaches the prompt (ADR-0053)

- `Content.setting` holds a frozen `Setting`, compared by identity (`eq=False`). `assemble_encounter`
  puts it on `Encounter.setting`, a field left out of dumps and the repr.
- `arbiter/prompt.py`: `SYSTEM_PROMPT`, `PROMPT_VERSION`, `WORLD` and `JUDGING_RULES` become
  `system_prompt(setting)`, `prompt_version(setting)`, `setting.world` and `judging_rules(setting)`,
  the functions cached per `Setting` object. `evals/grader_prompt.py`: `grader_system_prompt(setting)`.
- `resolve_encounter`, `tell`, the stand-ins and their about 40 calls in tests keep their
  signatures.

*Rejected:* a `prompt` parameter through `Tellings`, `tell` and `resolve_encounter`. It touches every
caller and allows an encounter from one world to be judged by the prompt of another.

### Choosing a setting

`SETTING` names a folder under `content/data/` (default `salt_caravan`; lower-case letters, digits and
underscores, as `DB_SCHEMA`). A name rather than a path: the server installs as a package, where a
path would depend on the host.

The server refuses to start, listing everything at once, when the setting is broken or too small for
a run: fewer than 8 challenges, 5 crew, 2 resting places with one that tends, 2 rites, 2 customs or 1
stance. Today a too small setting fails only when the first player starts. A `SETTING` with no folder
is refused with the names of the folders there are.

The client keeps a copy of the catalogue, so a new setting also needs `scripts/write_catalogue.py`,
which reads `SETTING` too and prints the setting it wrote. `test_catalogue_file.py` then fails, by
design: it holds the committed file to the shipped setting.

The simulation harness goes on playing Salt Caravan only; its bots and guard are built for it.

**What of the client stays Salt Caravan's**, unchanged here: `art.ts` and all pictures (keyed by
content id), the sounds of the other plan, the book's look, the word "caravan" in about ten lines of
text, the names in `localStorage`, and the page title.

### Owner alerts (ADR-0054)

| Kind | When | Push: title / message | Level |
|---|---|---|---|
| `run-started`, totals 1 to 10, then 25, 50, 100, 250, 500, 1,000, 2,500, 5,000 and 10,000 | each, unless the day's 24 are used | "A run was started" / "3 so far" | 2 |
| `run-started`, all others | when this kind's last push is an hour old | "Runs today: 7" / "142 in all", replacing the day's earlier one on the phone (`sequence_id`) | 1 |
| `stories-failing` | from the 2nd telling in a row that ends untold, across all runs; then at most once in 24 hours | "Stories keep failing" / "The last 2 could not be told. The server's log says why." | 2 |
| `runs-full` | a new run is refused; at most once in 24 hours | "The game is full" / "New runs are turned away until old ones are deleted." | 2 |

- **Untold means what the player saw:** three failed attempts, one that no retry can mend (a rejected
  key), or a story that was told but could not be saved. A told one sets the count back to 0.
- **Levels 1 and 2 make no sound** on the phone. The ntfy skill keeps every kind the public can set
  off at 2 or lower.
- **`run-started` stops at 24 pushes a UTC day.** With the other two that is far under the skill's 50
  per project. A flood of 5,000 starts makes at most 24 silent messages.
- **Wording.** Fixed templates that take only a count, with one emoji tag by the skill's list. No run
  id, seed, crew, place or error text.

**State** is a table `alerts` in the game's schema, one row per kind:

| Column | Meaning |
|---|---|
| `kind` | primary key |
| `total` | `run-started`: runs ever. `stories-failing`: untold in a row, set to 0 by a told one. `runs-full`: refusals ever |
| `day`, `today`, `pushes` | the UTC day, and this kind's events and pushes on it |
| `pushed_at` | the last push |

`decide(kind, tally, now)` takes the row and returns the new row and the push, or none; it alone
computes both. The ledger runs it in one transaction: `INSERT … ON CONFLICT DO NOTHING`, `SELECT …
FOR UPDATE`, then `clock_timestamp()` read after the lock is held and turned into UTC, `decide`,
`UPDATE`. So sleeps, and two servers during a deploy, lose and repeat nothing.

**Off the request path.** `notify(kind)` starts a task and returns.
- One `asyncio.Lock` around the ledger, so alerts hold at most one of the three connections, and
  `SET LOCAL lock_timeout` and `statement_timeout` of 2 s, so they do not hold it for long.
- The ledger is called with `asyncio.to_thread`, not `in_thread`, which would wait past a shutdown.
- The post goes to `NTFY_URL` with the topic in the JSON body, so no address holds it. 5 s timeout,
  one retry on a timeout, a dropped connection or a 5xx, never on a 4xx.
- A failure is one log line of ours: `HTTP <status>`, `timed out` or the error's class name, never its
  text, since the request holds topic and token. The `httpx` and `httpcore` loggers go to WARNING, as
  `psycopg`'s does: at DEBUG, `httpcore` can log a malformed header with its value.
- `close` waits up to 5 s, cancels what is left, then closes the HTTP client.

**Silent elsewhere.** Alerts exist only when `ENVIRONMENT=production`, `NTFY_TOPIC` is set and runs are
in Postgres. `npm run dev` loads the owner's `server/.env`, so the topic alone must not be enough.

**Where this leaves the ntfy skill's full build**, each for the ADR:

- *No settings page, and so no "Send test", levels or switches.* The game has no accounts, and an
  admin login for three silent messages is more to protect than it is worth. The first run after the
  deploy is the test. To stop all alerts, unset `NTFY_TOPIC`.
- *A push that fails is lost.* A failure alert then stays silent for up to 24 hours, and only the log
  shows it. The same holds for one cut off by a shutdown.
- *No stored alerts, no "seen".* A second outage within 24 hours of the last push is silent, even
  after a recovery.
- *No project-wide cap or "paused" message:* the kinds' own limits add up to 26 a day.
- *No hourly tick for the count.* The server sleeps. The last starts of a busy hour appear in the next
  message, whose total is always right; the day's last count may stay unsent. A milestone past the
  day's 24 is dropped.
- *The owner's own runs are counted*, since nobody is recognized.
- *Nothing is sent while the database is down*, nor when the server does not start. Render tells the
  owner about failed deploys.
- *No `click` link:* there is no page to open. *Topic and token are read at start*, like all settings.

*Rejected:* state in memory (every wake would send "the first start" again); one push per start (a bot
fills the phone); counting rows in `runs` (they are deleted after 90 days).

### `store: false`

`get_chat_model` passes `store=False` in its OpenAI branch. Every paid call is built there, the
bake-off's too. The game never refers to an earlier response, so nothing is lost.

## Changes

Paths without a root are under `server/src/narrative_rogue/`. Each commit leaves server, harness and
client tests, ruff and pyright green.

### Commit 1: OpenAI stores nothing

| File | Change |
|---|---|
| `engine/llm.py` | `ChatOpenAI(..., store=False, **kwargs)`, with the reason in a comment. A caller that passes `store` then gets a `TypeError`. |
| `server/tests/test_engine_llm_wire.py` | The request's body holds `"store": false`, streamed and not. |

### Commit 2: today's prompt, held

| File | Change |
|---|---|
| `server/tests/test_prompt_snapshots.py` (new) | *Responsibility:* the exact text sent. Compares system prompt, grader prompt and the user messages of the `dune` and `broker` test setups with files, byte for byte, and the prompt version with a constant. On a difference it writes the new text to pytest's `tmp_path` and names the file. |
| `server/tests/fixtures/prompt/system.md`, `grader.md`, `dune.md`, `broker.md` (new) | Made by running the test once against today's code and copying its output. |

**No later commit may touch these four files or the constant.** The test itself changes in commit 4,
only to call the new functions.

They stay after this plan. No source file shows the whole prompt any more, and paid results are
recorded by prompt version, so a change nobody meant, a library's new way of writing the schema
included, should be seen. They are a test's expected results, not generated files: they change only
when someone means to change the prompt.

### Commit 3: the setting's files are read

| File | Change |
|---|---|
| `content/data/salt_caravan/world.md`, `guidance.md`, `setting.yaml`, `example.yaml` (new) | As above. Write `example.yaml` with a throwaway test: `yaml.safe_dump(model.model_dump(mode="json"), sort_keys=False, allow_unicode=True)` for both models (without `mode="json"` the enums are refused). Then carry over what `prompt_example.py` says about the example, as comments. |
| `content/data/salt_caravan/stances.yaml` | Its opening comment names `prompt_example.py` and `JUDGING_RULES`: point it at `example.yaml` and `guidance.md`. |
| `content/problems.py` (new) | *Responsibility:* one problem found in a setting, and where. *Exports:* `Problem`. Moved with its helper from `checks.py`, which imports `library.py` and would otherwise close a circle. |
| `content/setting.py` (new) | *Responsibility:* what a setting is beyond its pieces, and reading it. *Exports:* `Setting`, `Guidance`, `SettingWords`, `read_setting(files, problems)`. |
| `content/loader.py` | The three required files and the optional one; each problem names file and heading. All four count into the content hash. CRLF reads as LF. Other files that are not YAML are ignored, as now; a misspelt name shows as the right one missing. `SETTINGS_DIR` and `setting_dir(name)`; `DEFAULT_SETTING_DIR` stays. |
| `content/library.py`, `checks.py` | `Content` takes and exposes `setting`; `with_replaced` passes it on. `checks.py` imports `Problem`. |
| `server/tests/fixtures/content/` | `world.md`, `guidance.md`, `setting.yaml`, with `company: caravan` so that `dune.md` and `broker.md` hold, and the shipped `carried_things`, which `test_arbiter_enforce.py` relies on. No example. |
| `server/tests/test_content_loader.py` | See Tests. |

The content hash changes. Stored runs log "other content" and play on.

### Commit 4: the prompt is built from them

| File | Change |
|---|---|
| `arbiter/encounter.py` | `setting` on `Encounter` (`InstanceOf[Setting]`, `exclude=True`, `repr=False`), set in `assemble_encounter`. |
| `arbiter/prompt.py` | The functions above, and `worked_example(setting)`, the validated encounter (with `setting` added) and episode, or None. The engine's rules stay as text in today's order with the setting's inserted. The comment on the rules' history keeps what concerns the engine's rules. |
| `arbiter/prompt_example.py` | Deleted. |
| `arbiter/held_things.py` | Reads `encounter.setting.words.carried_things`. |
| `arbiter/resolve.py`, `evals/cost.py` | `system_prompt(encounter.setting)`. |
| `arbiter/__init__.py` | Exports `system_prompt`, for the start-up check (ADR-0017). |
| `evals/grader_prompt.py`, `grader.py` | `grader_system_prompt(setting)`; `_ask` and `grader_input_tokens` take the encounter's setting. |
| `evals/run_command.py`, `runner.py` | `prompt_version(...)` of the content's setting. |
| `test_arbiter_prompt.py`, `test_arbiter_resolve.py`, `test_evals_cost.py`, `test_evals_grader.py`, `test_prompt_snapshots.py` | The functions in place of the constants; the example's tests use `worked_example` of the shipped setting. |
| `.context/decisions/0052-…`, `0053-…`, index | Promoted. |

### Commit 5: a setting can be chosen

| File | Change |
|---|---|
| `settings.py`, `server/env.example`, `server/tests/test_settings.py` | `SETTING`. |
| `server/tests/test_render_blueprint.py` | `SETTING` in `NOT_IN_BLUEPRINT`: "the default is the game that is deployed". |
| `run/roll.py`, `server/tests/test_run_roll.py` | `shortages(content, road_length)` returns every reason the content is too small, in place of the checks spread over four functions. `new_run` raises them as one `ValueError`, in today's words. A road without rests needs no resting place. |
| `api/app.py`, `server/tests/test_api_startup.py` | Loads `setting_dir(settings.setting)`; at start raises on `shortages` and builds the system prompt, so a broken example stops the start. |
| `api/runs.py` | The 503 says `store_full`; the 409 says "the {company} has gone on from here". Same words as today. |
| `scripts/write_catalogue.py` | The setting `SETTING` names, printed. |
| `server/tests/test_other_setting.py`, `server/tests/fixtures/night_ferry/` (new) | See Tests. The folder holds only `world.md`, `guidance.md` and `setting.yaml` of a night ferry. |
| `README.md` | "Build another world", below. |
| `CLAUDE.md` | `content/` and `arbiter/` lines; a guardrail is stated in `arbiter/prompt.py`, never in a setting's `guidance.md`; where the held prompt is and how a meant change updates it. |
| `.context/development.md` | A section "Another setting": the files, the sizes, `SETTING`, the catalogue and its test. |
| `concept/decisions.md` | Entry of 2026-12-28, the owner's words apart from the agent's choices. |

README text:

> A world is one folder of text files. Salt Caravan's is
> `server/src/narrative_rogue/content/data/salt_caravan/`:
>
> - `world.md`: how the world works. `guidance.md`: how the AI judges and tells in it.
> - `challenges/`, `crew.yaml`, `items.yaml`, `rites.yaml`, `customs.yaml`, `stances.yaml`,
>   `conditions.yaml`, `moods.yaml`, `wounds.yaml`, `resting_places.yaml`: what is in it.
> - `setting.yaml`: a few words the game uses in its own sentences. `example.yaml`: one encounter told
>   well, which shows the AI the form (optional).
>
> Copy the folder, rewrite it, and start the server with `SETTING=<your folder>`. It lists what is
> missing. A run needs 8 challenges, 5 crew, 2 resting places (one that treats wounds), 2 rites, 2
> customs and a stance. Then run `scripts/write_catalogue.py` with the same `SETTING`, so the client
> knows your crew.
>
> No Python changes. The pictures and the book's look are Salt Caravan's, and so are a few words in
> the client. A complete second world has not been tried yet.

### Commit 6: owner alerts

| File | Change |
|---|---|
| `alerts/__init__.py`, `alerts/kinds.py` (new) | *Responsibility:* which alerts exist, what they say and when. *Exports:* `AlertKind` (`StrEnum`), `Tally`, `Push`, `decide`. Pure. |
| `alerts/ledger.py` (new) | *Responsibility:* the `alerts` table. *Exports:* `AlertLedger(pool)` with `create_missing()`, `record(kind) -> Push \| None`, `clear(kind)`, which writes only where the count is not 0. |
| `alerts/owner.py` (new) | *Responsibility:* the one way to alert the owner. *Exports:* `Alerts` (protocol: `notify`, `recovered`, `close`), `OwnerAlerts`, `NO_ALERTS`. Never raises. Keeps its tasks in a set. |
| `run/postgres_store.py` | A read-only `pool`, so that alerts share the few connections. *Rejected for now:* a database module of its own; a third table would earn it. |
| `settings.py`, `server/env.example`, `render.yaml` | `NTFY_TOPIC`, `NTFY_TOKEN` (both `sync: false`, `repr=False`, outer spaces and line ends stripped), `NTFY_URL` (`https://ntfy.sh`). |
| `logging.py`, `.context/python-logging.md` | `httpx` and `httpcore` at WARNING. |
| `server/tests/test_render_blueprint.py` | `TOPIC` joins the secret-looking names. |
| `api/app.py` | Builds the alerts inside the store's context where the store is a `PostgresRunStore`, and closes them after the tellings and before the store. If the table cannot be made, logs an error and goes on without. `AppParts.alerts` defaults to `NO_ALERTS`, so tests and the harness send nothing. |
| `api/runs.py` | After a new run is saved: `RUN_STARTED`. On `StoreFull`: `RUNS_FULL`. |
| `api/tellings.py` | Keyword `alerts: Alerts = NO_ALERTS`. In `_finish`, after each publish: `recovered(STORIES_FAILING)` for a told story, outside the `try`; `notify(STORIES_FAILING)` on each path that shows `untold`. A telling cancelled by shutdown is neither. |
| `server/pyproject.toml`, both locks | `httpx` moves from the dev to the runtime dependencies. It is already in the runtime lock through `langchain-core`; the version stays. |
| `.context/decisions/0054-…`, index | Promoted, with the list of differences from the skill. |
| `.context/deployment.md` | The kinds, the variables, the `alerts` table (the text says "its one table" today), how to stop alerts, and that the first run is the test. |
| `CLAUDE.md` | `alerts/` in the package list; an alert says only what its template says. The paragraph on whose data the system holds names ntfy and `store: false`. |
| `concept/decisions.md` | The owner's word on alerts. |

The commit message flags `httpx`: it now sends a credential, `NTFY_TOKEN`, to a third party, ntfy.sh.

Afterwards the implementer hands the owner the ntfy skill's checklist, without its settings page step,
and archives this plan.

## Tests

- **Prompt:** `test_prompt_snapshots.py` against the four files of commit 2.
- **Loader:** each required file missing; a heading missing, unknown or twice; an empty section; a rule
  line without `- `; an unknown key in `setting.yaml`; an example that is not a mapping; CRLF files give
  the same texts. The hash follows each new file. `with_replaced` keeps the setting.
- **Another world** (`test_other_setting.py`), on a copy of the shipped folder with the night ferry's
  three files over it and no example, chosen through `SETTING` with `SETTINGS_DIR` pointed at the copy:
  - system and grader prompt hold its laws, rules and words, and none of the words caravan, salt,
    desert, camel or unseen, nor anything from `guidance.md`'s introduction;
  - an episode that names a thing on the ferry's list and not carried has that beat dropped, and one
    naming a needle, which is not on the list, keeps it;
  - the server starts, a run is started, and one threshold is told by the rehearsal;
  - two settings loaded side by side keep their own prompts and versions.

  The people and places stay Salt Caravan's there. Writing eight challenges for a test would prove
  only that YAML loads, which the loader's own fixture already does.
- **Start** (`test_settings.py`, `test_api_startup.py`): a bad `SETTING` name; one with no folder; a
  setting too small in three ways refused with all three named; a broken example.
- **Alerts, decisions** (`test_alerts_kinds.py`): starts 1, 10, 11, 25; the hour; a new UTC day; the
  cap of 24; one untold, two, a told one between; 24 hours. Every template's fields are counts only.
- **Alerts, table** (`test_alerts_ledger.py`, needs the local Postgres like the store's): state
  survives a new ledger. Two threads record the 25th start while a third connection holds the row;
  once both wait it lets go, and one push comes out.
- **Alerts, sending** (`test_alerts_owner.py`, with `httpx.MockTransport`): body and headers; one retry
  on 503 and on a timeout, none on 429; a ledger that raises, a ledger that hangs and an ntfy that
  hangs leave the caller and `close` within their time; topic and token are in no log line of ours,
  and the two HTTP loggers stand at WARNING.
- **Alerts, wiring** (`test_api_startup.py`), with a stand-in store that has a `pool` and a fake
  ledger: production settings with a topic build alerts, and a start reaches them; the same settings
  in development build none; order at shutdown is tellings, alerts, store.
- **Routes** (`test_api_runs.py`, `test_api_concurrency.py`), one recorder given to both the app and
  its `Tellings`: a start notifies once and a refused pick never; the full store notifies; told, untold,
  a crashed telling and a failed save each call the right one once; one cancelled by shutdown calls
  neither.

Break each guard once to see its test fail: the production check, the cap, the 24 hours, the row lock.

Before commit 6 is done, install the package without `-e` into an empty folder in the scratchpad and
check that the `.md` files are in it, as Render installs it.

## Out of Scope

- Any change to the prompt, the schema or the rules' wording; a paid bake-off.
- A second playable world, settings with other counts, and simulated runthroughs of another setting.
- Client changes.
- The variables on Render, the topic and the apps, which are the owner's.
- `LANGSMITH_*` in `render.yaml`: the other plan checks at the first deploy that tracing is off.
