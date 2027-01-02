# CLAUDE.md — worlds-into-games

Two browser roguelikes on one engine and one site, "Salt Caravan" (`/play/`) and the heist "The Long
Weekend" (`/long-weekend/`): the player leads a crew down a road of thresholds, fills a loadout from fixed slots, and an LLM arbiter (GPT-6 Luna on OpenAI, with no
fallback to another provider) judges each encounter and writes it as a storybook episode. All
game content is generated before release and fixed at ship; encounter resolution is the only LLM
work during a run. A solo hobby project, deployed on Render. The product decisions, and what is
still a hypothesis, are in `concept/decisions.md`; read it before changing anything the player
sees or the arbiter decides.

## Whose data this system holds

Nobody's. Players play anonymously and never type free text, so model calls carry only fixed game
content and the player's slot choices. Runs are stored (in production in the owner's shared
Postgres, deleted after 90 days untouched, or one where no encounter was finished) with nothing about the player: a random id, content ids,
choices and told stories. The client keeps up to four things in `localStorage`: the reading pace
(`salt-caravan.pace`) and the sound settings (`salt-caravan.sound`), both for both games, and the random id
of this browser's run in each game (`salt-caravan.run`, `long-weekend.run`), the only way to that
run (ADR-0048). A story the player keeps is a file made in the browser and never sent, without the run's id
(ADR-0071). Pirsch counts visits to the overview and the site's games, and six actions
(`client/src/analytics.ts`), without cookies and only on the live site; it works out a visitor number for the
day from the IP address. `client/privacy/index.html` says all
this to players: change it, and its date, in the same commit as anything stored or sent. OpenAI is
told to store no call (`store: false`), and the owner's alerts through ntfy hold fixed words and
counts, nothing about a run (ADR-0054). No quota or bot check is
planned (spend is capped in OpenAI's dashboard, and the number of stored runs by the
server); one would process players' IP addresses or device identifiers, which are personal data, so
settle how they are stored and for how long before building it.

## Run and test

All from the repository root (Windows venv paths; on Unix use `server/venv/bin/`).

```
install: server/venv/Scripts/python -m pip install -r server/requirements-dev.txt && server/venv/Scripts/python -m pip install --no-deps -e server
         npm run client:install
dev:     npm run dev [-- haiku|rehearsal] [world]   # server and client together, restarted by any change;
                                            # reads server/.env if present; agents pass rehearsal or haiku
         (separately: server/venv/Scripts/uvicorn worlds_into_games.api.app:app --reload
          --app-dir server/src, and npm run client:dev, which proxies /api to localhost:8000)
world:   npm run world -- new|check|prompts|build <name>   # a world's own tools
arbiter: ARBITER=live      (default: GPT-6 Luna on OpenAI, spends tokens; production's only
                            mode; without OPENAI_API_KEY the server refuses to start)
         ARBITER=haiku     (Claude Haiku via the Claude Code CLI: real prose, no OpenAI spend)
         ARBITER=rehearsal (keyless placeholder episodes, free; sessions without the key)
test:    server/venv/Scripts/pytest server/tests
         server/venv/Scripts/pytest harness/tests
         npm run client:test
         npm run test:scripts
lint:    server/venv/Scripts/ruff check server/src server/tests harness
         npm run client:lint
simulate: server/venv/Scripts/python -B harness/simulate.py --out <empty folder outside the repo>
```

`harness/` is development tooling, never shipped: simulated runthroughs, where bots play whole
roads through the API in-process under a hermetic guard, on the rehearsal or Haiku judge
(`harness/README.md`).

`server/tests` skips the tests that need Postgres unless `TEST_DATABASE_URL` names a local test
database: run them when you touch a store, the alerts' table or a run's shape. That, type checks,
the client build, autofix, relocking dependencies and the arbiter bake-off (dry run, paid runs,
scoring): `.context/development.md`. Paid bake-off runs stay on the owner's machine. Cloud sessions
run on Linux with `server/venv/bin/`, and `bash scripts/cloud-setup.sh` is the environment's setup
script.

## Stack

- Server dependencies are locked with pip-compile: a new one goes into `server/pyproject.toml`,
  then both lock files are recompiled (`.context/development.md`). Never `pip install` a package
  by name.
- `render.yaml` is held by `server/tests/test_render_blueprint.py`: a new setting goes into
  `settings.py`, `server/env.example` and `render.yaml` together, or the test fails.

## Conventions

- `worlds_into_games/settings.py` is the only module that reads the environment; everything else
  takes a `Settings` value, but for `engine/llm.py`, which asks `get_settings()` for the key where it builds a
  model.
- Every LLM call goes through `engine.llm.generate_structured()` with a Pydantic output model;
  never a raw `.invoke()`. Model ids and default efforts live in `engine/llm.py` only, prices in
  `engine/cost.py`; the bake-off's arms in `evals/arms.py` name the effort labels they compare.
- A price in `COST_PER_MILLION` comes only from the provider's official pricing page, with its
  source and the date checked; a model without one is refused for any paid bake-off run.
- Server packages: `api/` (FastAPI: routes, the projection of what the player may see, the
  running tellings), `engine/` (LLM calls), `arbiter/` (encounter resolution: prompts, episode
  schema, validation, consequence caps), `run/` (the run engine: rolling a run with its
  resting places, whether a world can be played at all, a resting place's actions and recon,
  exchange, turning a Set out into an encounter, the retry rule, applying an outcome, storage in
  files or in Postgres), `content/`
  (loading a setting: one folder of files in `worlds/` at the repository's root; a server holds the
  worlds `worlds/site.json` lists, or the one `SETTING` names alone; ADR-0052, ADR-0059, ADR-0064),
  `alerts/` (silent pushes to the owner's phone, in production only), `evals/` (the judging
  harness), `world_kit/` (the tools for whoever makes a world; the server never imports it).
- `run/` and `api/` import only what `worlds_into_games.arbiter` exports (ADR-0017, held by
  `test_run_import_boundary.py`); the `api/views/` package is the only projection of run state
  and content into responses (`api/rest_views.py`, the resting place's part, builds on it), and
  its `run.py` alone projects what a threshold hides; it never sends
  what a threshold not yet crossed hides, recon's finds included (ADR-0021, ADR-0031), nor, once
  it is crossed, its rolled parts, hook or deciding lines (ADR-0036).
- The prompt's exact text is held in `server/tests/fixtures/prompt/`: it changes only when a change
  to the prompt is meant (`.context/development.md`, "Another setting").
- A route that loads a run holds `tellings.hold(run_id)` from the load to the save, and calls the
  store through `in_thread` (`api/store_calls.py`; ADR-0047). It gets the run's content with the run, from
  `api/loaded_run.py`: a run stays in its own world, and no route picks one for it (ADR-0064).
- The client is built once per game of `worlds/site.json` (`client/build.mjs`), each holding its own world
  only. With `SETTING` a build is that world's game alone, without the owner's overview, legal pages, host
  or visit count (`buildFor` in `client/world/site.ts`; ADR-0065).
- No world's words stand in the client's code or in what the server says to a player: such a sentence is a
  key of `book.yaml`, with a neutral default in `content/book.py`. Exceptions: the overview, `store_full` in
  `setting.yaml`, and the browser's keys `salt-caravan.pace` and `salt-caravan.sound`. The leak tests hold
  this on `worlds/long_weekend/`, a heist (`.context/development.md`, "Another setting").
- The client sends an action once: where its answer is lost it reads the run again, never sends the
  action again, since a Set out costs a paid telling (ADR-0050).
- An alert to the owner goes through `alerts.owner.Alerts` and says only what its template in
  `alerts/kinds.py` says; a kind visitors can set off stays silent on the phone (ADR-0054).
- The server, not the arbiter, enforces the consequence caps and decides who is lost.
- The game holds no table of what a weakness needs or can cross: a server check only bounds
  outcomes, never decides one, and each such guardrail is also stated in `arbiter/prompt.py`,
  never in a setting's `guidance.md`, which holds how its world judges.
  Tables that measure the arbiter live in `evals/` (`concept/decisions.md`, "A narrative rogue,
  not a rules engine"; ADR-0013).
- Logging is Loguru with `{}` placeholders (`.context/python-logging.md`).

## Deeper context

- `concept/decisions.md` — the owner's product decisions for the game; read before changing game
  rules, content or the arbiter's role
- `../worlds-into-games-pm/references/design/` — the owner's earlier design documents, and
  `artifacts/mockups/` there the storybook mockups, in the private -pm repo (cloned beside this
  one, in cloud sessions too); `concept/decisions.md` wins where they differ
- `.context/development.md` — the commands not listed above
- `.context/deployment.md` — the Render services, and what was seen on the live site or is still to check there
- `.context/python-logging.md` — logging conventions for server code
- `.context/decisions.md` — the ADR log's index, with one file per decision in
  `.context/decisions/`; read it before reversing an earlier choice

## Plans and decisions

Plans are committed in `.plans/`; an implemented plan moves to `.plans/completed/` as
`YYYY-MM-DD_<slug>.md`, dated the day it is archived. Plan frontmatter is optional.
A decision taken while planning is recorded in the plan, with its reason, before the plan is
carried out. A decision worth an ADR gets its own file in `.context/decisions/` during
implementation, plus one title line at the bottom of the index, `.context/decisions.md`.

## Hard rules

- Never read or write `.env` files, and never ask for or accept production credentials. The
  variable templates are `server/env.example` and `client/env.example`, with no leading dot.
- No production personal data in a context window. Work against synthetic data.
- Never commit secrets, generated files, or anything under `DOCS/` (the owner's regenerated
  documents, such as sample episodes, gitignored). One generated file per world is committed:
  `worlds/<name>/generated/client.json`, written by `npm run world --
  build <name>` after a change to the world's files, the catalogue view or
  a default in `content/book.py` (ADR-0060). One more is committed: `client/src/testing/serverSamples.ts`,
  sample answers that hold the client's types, written by `server/venv/Scripts/pytest
  server/tests/test_api_samples.py --write-samples` (ADR-0069).
- The postal address and the contact email of the legal pages stand encoded in their HTML and never in
  plain text anywhere: no file, commit message, build or page source (`client/src/site/plain.ts`).
- Players never send free text to the server; nothing a player could type may reach a prompt.
