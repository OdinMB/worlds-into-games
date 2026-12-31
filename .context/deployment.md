# Deployment

The project deploys on Render from the committed blueprint, `render.yaml`, which
`server/tests/test_render_blueprint.py` holds to the settings loader and the `env.example` files.
The `side-project-render` skill covers changes to it, the database, the client-IP check and the
first deploy.

## Services

- `worlds-into-games-api`: the FastAPI server on the native `python` runtime, region Frankfurt. It
  installs from `server/requirements.txt` and then the package with `--no-deps`; `PYTHON_VERSION`
  copies `.python-version`. Health check: `/api/health`. Uvicorn's graceful shutdown is 20 s
  (`--timeout-graceful-shutdown`), inside Render's default of 30 s; the free plan refuses a
  `maxShutdownDelaySeconds` of our own (seen 2026-12-31).
- `worlds-into-games`: the client as a static site (ADR-0056): the overview at `/`, Salt Caravan at
  `/play/`, The Long Weekend at `/long-weekend/`, the legal notice at `/imprint/`, the privacy page at
  `/privacy/`. It rewrites `/api/*` to the backend's public address, and each of the four folders, with and without its last slash, to
  its page. Any other address is a 404. `NODE_VERSION` copies `.node-version`. Its build runs once for
  each game of `worlds/site.json` (`client/build.mjs`, ADR-0065); a further game needs its two rewrites
  and a `Cache-Control` header for its own `assets/`. Files in `assets/` are named by their content, so
  browsers keep them for a year; pages and `world/` have Render's default, which its documentation
  doesn't state.

Both services build from the repository's root, without a `rootDir`, since both read `worlds/`
(ADR-0059); the server is told where it is by `WORLDS_DIR`, and holds the worlds `worlds/site.json` lists,
each of which must be playable or the server does not start (ADR-0064). To host one world alone, set
`SETTING` to its folder's name on both services, in the dashboard; the site is then that game without the
overview, the legal pages and the visit count, and the rewrites of `/imprint` and `/privacy` lead nowhere. Each service's `buildFilter` names the
folders whose changes deploy it. Render does not say whether leaving `rootDir` out of the blueprint
clears it on a service that has one: where the services were created before this change, check in the
dashboard that *Root Directory* is empty on both.

**Checks.** GitHub runs `.github/workflows/checks.yml` on every push and pull request: style, types, every
test (the database's too, on a throwaway Postgres) and the client's build. Render deploys a commit of `main`
once both of its jobs are green. They hold no secret and make no model call. The actions and the database image
are pinned: a new Postgres release goes into `docker-compose.yml` and the workflow together.

Secrets (`DATABASE_URL`, `OPENAI_API_KEY`, `NTFY_TOPIC`, `NTFY_TOKEN`, `LANGSMITH_API_KEY`) are
`sync: false`: Render asks for them once, when the blueprint is first created. A variable added to the
blueprint later is set by hand on the service's Environment page. `LANGSMITH_TRACING` is fixed at
`false`: switched on, it would send every encounter to LangSmith, which the privacy page does not name.

The backend's plain settings are in the blueprint too: among them `RUN_SPEND_CAP_USD` (`0.10`),
the dollars one run may spend on model calls before Set out is refused (`.context/development.md`,
"A live run").

**Rolling back.** Once the site is online with both games, never roll the server back to a version from before
runs named their world (ADR-0064): it would start a Salt Caravan run for a player of the other game, and
answer 500 for that game's stored runs. Salt Caravan's are stored as before, so either version reads them.

## The free plan

The backend is on Render's free plan, the owner's choice (2026-12-28). It sleeps after 15 minutes
without a request and takes about a minute to wake; its disk is lost each time. The client lives
with that (ADR-0050): it wakes the server as soon as the site loads, the crew pick works meanwhile,
and an open run keeps the server up while someone is at the page. An action waits up to three minutes
for the server to wake, then is given up unsent, so none arrives hours later. A restart in the middle of a
telling loses that telling and nothing else: the run stands before its threshold, and the player
sets out again. On a paid plan nothing in the client needs changing.

With `ENVIRONMENT=production` the server serves no `/docs`, `/redoc` or schema.

## The database

Runs are kept in the Postgres instance the owner's projects share, one row per run (ADR-0046); the
production server refuses to start without `DATABASE_URL`. The owner runs all SQL there, by the
`side-project-render` skill (`references/shared-postgres.md`).

- **Database, login and schema:** all `worlds_into_games`. The server creates the schema and its
  tables, `runs` and, where alerts are on, `alerts`, on its first start, with the `CREATE` right that
  skill gives the login on its own database. A login without it works too, once the schema has been
  made for it.
- **Connection limit:** 10, for a pool of 3 (`DB_POOL_SIZE`): during a deploy the old and the new
  server each hold one, and the rest is for the owner's own sessions.
- **Address:** a password in `DATABASE_URL` is letters and digits, or percent-encoded. The server
  refuses to start on one with a bare `%`, `@` or `/`, and says so without quoting it.
- **Joined:** 2026-12-29.
- **Data sensitivity:** no personal data (the owner's statement, 2026-12-28). A row holds a random
  id, content ids, the player's choices from fixed options, and the told stories.

**Room.** Runs not saved for 90 days are deleted when the server starts. The game stores at most
5,000 runs (`MAX_RUNS` in `run/postgres_store.py`), about 100 MB. At that number new players read
*Too many caravans are on the road. Try again another day.*, the server logs a warning, and runs
already stored play on. To look, and to make room by deleting the runs untouched longest, as the
project's login:

```sql
SELECT count(*), pg_size_pretty(pg_total_relation_size('worlds_into_games.runs')) FROM worlds_into_games.runs;
DELETE FROM worlds_into_games.runs WHERE saved_at < now() - interval '30 days';
```

## Alerts to the owner

The production server sends the owner silent pushes through ntfy (ADR-0054, `alerts/`):

| Kind | When |
|---|---|
| A run was started | the first 10 runs and round totals (25, 50, 100, …) one by one; the others as one updating count, at most once an hour; at most 24 pushes a UTC day |
| Stories keep failing | from the second story in a row that no player was told, at most once in 24 hours |
| The game is full | when a new run is turned away, at most once in 24 hours |

- **On:** `NTFY_TOPIC`, long and random, since whoever knows it can read it; `NTFY_TOKEN` where the
  topic is reserved. `NTFY_URL` is `https://ntfy.sh`. Without a topic, or outside production, nothing
  is sent and the log says so at the start.
- **Test:** the first run started after the first deploy pings "A run was started". Later, with more
  than 10 runs counted, a new run may bring nothing for an hour; deleting the `run-started` row makes
  the next run ping again, and starts the total again.
- **Off:** remove `NTFY_TOPIC`. The kinds have no switches of their own.
- **What a push says:** fixed words and counts. The details are in the server's log.
- **State:** the table `alerts`, one row per kind. Deleting a row starts its count again.
- A push that fails is lost, and the log says `was not sent: HTTP <status>`, `timed out` or the
  error's class.

## Visit counts

The overview and the site's games each count a visit with Simple Analytics (`client/src/analytics.ts`),
without cookies; the legal pages count none, nor does a game built alone. The script is loaded only by a
production build on a public host name, so nothing is sent from a development machine. A browser that asks not to be tracked is not
counted. The free plan asks for a credit in the footer that carries the site's host name:
`PUBLIC_HOST` in `client/world/site.ts`, written into the three pages by the build.

## Not yet deployed

Waiting for the first deploy, with the owner at Render's dashboard:

- **The host name.** `PUBLIC_HOST` in `client/world/site.ts` is the name Render is expected to give. Correct
  it there, and nowhere else, if the name or a domain of its own turns out otherwise.
- **The pages.** `/play`, `/imprint` and `/privacy` open with and without a last slash, an unknown
  address is a 404, and the game keeps its `#…` through a reload.
- **Caching.** A picture under `/assets/` answers with `max-age=31536000, immutable`; a page does not.
- **Visit counts.** Before the deploy the owner adds the site in Simple Analytics, on a free slot. Then a
  visit to the overview and one to the game count one each, and leafing through the book adds none.
- **What the privacy page says.** No answer carries `Set-Cookie`; the backend's access log holds no
  visitor's address; the date on the page is the day its words last changed.

- The database, login and address (above), before the blueprint is created: without them the server
  does not start.
- The ntfy topic and token (above), and the owner's apps subscribed to the topic. The first run
  started then shows whether alerts arrive.
- After 15 idle minutes, open the site: what `/api/health` answers through the rewrite while the
  server wakes, and how long that takes.
- Whether the beats of a telling arrive one by one through the rewrite. If it holds the stream back
  until it ends, the client must follow tellings on the backend's own address.
- That `/api/health` is never answered from the CDN's cache.
- The first-deploy checklist (`side-project-render`, `references/first-deploy-and-domain.md`),
  including correcting the rewrite's backend address if Render added a suffix to the service name.
- That a push to `main` deploys by itself once its checks are green, and not when one is red (`autoDeployTrigger:
  checksPass`, with `.github/workflows/checks.yml`). Read in Render's documentation, not seen.
- Uvicorn runs with `--no-proxy-headers`, so the app sees the scheme as `http`; the ASGI middleware
  in `side-project-render`'s `references/client-ip.md` sets it, and is added when the app first
  builds URLs or reads the visitor's address.
- The client-IP check, needed only if a quota or bot check ever uses the visitor's address (none
  is planned): the rewrite and the backend's own address must show the same hop count, or the
  client calls the backend directly (`references/client-ip.md`).

The game needs no in-game spend gate, daily spend cut-off or per-player quota: the owner caps spend
in OpenAI's dashboard, and Set out keeps its cap per run (`RUN_SPEND_CAP_USD`)
(`concept/decisions.md`, "Access").
