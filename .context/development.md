# Development commands

The commands most sessions need (install, dev servers, tests, lint) are in `CLAUDE.md`. These are
the rest. All run from the repository root; on Unix replace `server/venv/Scripts/` with
`server/venv/bin/`.

## Server

```bash
server/venv/Scripts/pyright -p server server/src                                 # type check
server/venv/Scripts/pyright -p server server/tests harness                       # tests and harness, too
server/venv/Scripts/ruff check --fix server/src server/tests harness      # lint + autofix
```

`-p server` points pyright at `server/pyproject.toml`, whose `venv` setting makes it resolve imports
from `server/venv`; run from the root without it, pyright picks another Python and reports false
unknown-import errors.

### First-time setup

```bash
python -m venv server/venv                     # the Python in .python-version
server/venv/Scripts/python -m pip install -r server/requirements-dev.txt
server/venv/Scripts/python -m pip install --no-deps -e server
```

`python -m pip`, not `pip`: the install may update pip itself (`pip-tools` needs a recent one), which
`pip` refuses to do on Windows.

On Linux, as in a Claude cloud session, `bash scripts/cloud-setup.sh` does this with `python3`
and `server/venv/bin/`, and installs the client from its lock.

### Who tells encounters (ARBITER)

`ARBITER` picks the model behind each encounter (ADR-0022, ADR-0025). It defaults to `live`
everywhere, and production refuses the others. A `live` server without `OPENAI_API_KEY` in its
process environment refuses to start, naming the stand-ins: a session without the key, an agent's
included, starts the server with `ARBITER=rehearsal` or `ARBITER=haiku`.

- `rehearsal`: the bake-off's fake arbiter, streamed. Legal episodes with placeholder prose, no key,
  no cost, the same episode for the same seed. For building and testing the game's flow.
- `haiku`: Claude Haiku at low effort through `claude -p` on this machine, using its Claude Code
  login (a cloud session's, or yours). Real prose and judgement, no OpenAI key, about 50 s an
  episode and unstreamed. It runs unattended; it needs only `claude` on the PATH and logged in.
  Haiku is not the arbiter: confirm anything it shows about judgement live or in the bake-off.
- `live`: GPT-6 Luna on OpenAI; needs `OPENAI_API_KEY` and spends about a cent per 8 encounters.

In code, `api.stand_ins.stand_in_for(settings.arbiter)` gives the model for each attempt as
`model_for(encounter, seed)`, or None for `live`; pass its result as `resolve_encounter`'s
`chat_model`. `rehearsal` itself is in `api/rehearsal.py`, the only module of the server that imports
`evals`; a live server never loads it.

### Playing locally

`npm run dev -- [live|haiku|rehearsal] [world]` (`scripts/dev.mjs`) starts the server and the client dev
server and prints the address, `http://localhost:5173/play/`. With a world, or one that `SETTING` names in the
shell, it plays that game alone. Without, it shows the owner's site with its first game, Salt Caravan; at
another game's address it says how to start that one. A `SETTING` in `server/.env` doesn't count, since the
client can't see that file. It writes the world's `client.json` first and after every change to its texts, and starts the
server again with it, or with a change to the server's code. It does so itself, without uvicorn's `--reload`,
which on Windows sends Ctrl+C to everything in the terminal. A change that breaks the world is named and
left out until it is mended. On the site, `/` is the overview, `/imprint/` and `/privacy/` the legal pages
(ADR-0056), each with its last slash here; an address without a page is a 404. To see the whole site with
every game, run `npm run client:build`, then `npm --prefix client run preview`. In the game, pick five of the ten crew (or draw five), and walk the road of 8 thresholds, Set out at
each.
Under the default `live` a whole road costs about 1 cent at the bake-off's measure, and the
server logs each threshold's calls and spend with the run's id (start it as "A live run" below
says); under `rehearsal` a telling takes a few seconds and costs nothing.

- Without `DATABASE_URL`, runs are kept as `server/runs/<run id>.json` (gitignored; `RUNS_DIR` names
  another folder), one file each, replaced after every change; a run picks up where it was last
  saved, after a reload or a server restart.
- Each browser plays its own run, whose id it keeps in `localStorage` (`salt-caravan.run`, and `<name>.run`
  for another world, with hyphens in its name; ADR-0048): remove that entry to come back to the crew pick, or open a private window for a second
  run beside the first. *Begin a new run* on the Settings tab ends the open one first, after asking
  (`POST /api/runs/{id}/end`, which ends it as `left`); a finished run stays open after a reload
  until *Set out again*.
- A run is stored with its world (Salt Caravan's without, as runs were before they named one; ADR-0064). A
  server that doesn't hold that world answers 409 and leaves the run as it is.
- A run rolled on other content still loads, with a warning, and plays on while every id it stands
  on resolves. Reading one that names an id the content has since lost (`run/stale.py`), acting on
  it or ending it answers 409 and saves nothing, and one whose file no longer reads as a run answers
  500: the crew pick then says the book could not find the player's place, and a new run may begin.
- Stop the server to see the pages as they are while it sleeps: the client polls `/api/health` and
  goes on by itself once the server is back (`client/src/api/awake.ts`). An action pressed meanwhile is
  given up after three minutes and never sent (`PATIENCE_MS` in `client/src/api/client.ts`); opening the
  book, and reading the run again after an answer was lost, wait without an end.
- A telling runs on the server (`api/tellings.py`), so closing the tab does not stop it; the
  reopened page follows it from its first event (`GET /api/runs/{id}/telling`, server-sent
  events). Set out saves the run as it stands before the telling starts, so a store that cannot be
  written refuses it before anything is paid for. Nothing more is saved until the telling ends, so a
  restart mid-story leaves the run before its threshold.
- Driving the API in-process (tests, a simulator): build an app of your own with
  `api.app.create_app(settings, parts=AppParts(worlds, store, tellings, seed=...),
  configure_logging=False)`, `worlds` being each world's content by its folder's name. The parts and the
  spend cap are on its state from the start, since its lifespan does not run under httpx's
  `ASGITransport`; the caller closes the tellings.
  `FileRunStore` takes any folder and creates it on the first save; `Tellings(store, worlds,
  partial(rehearsal, pause_s=0), retry_pauses=())` tells without waiting (`serving` in
  `server/tests/api_support.py` does exactly this, and `harness/roads.py`). To test the wiring
  itself, `create_app(settings)` without parts builds everything from its settings in a
  lifespan that runs under `with TestClient(app)` (`server/tests/test_api_startup.py`).
- The book's spreads are hash routes, as in the style kit's prototype: `#challenge` (where the
  book opens on the road), `#rest` (the resting place, only while its visit is open: after a told
  threshold that leads to one, the book opens there; it stays through the telling that sets out from it, every action then
  refused, and once that telling ends it resolves to `#challenge`),
  `#crew-<member id>` (the one Crew spread, showing that member on its
  right page; `#crew` opens the first walking member, and every crew route is one spread, so
  moving between members redraws without a page turn: `spreadKey`), `#items`, `#rites`,
  `#settings` (the gear tab, last on the road; it opens during a telling too), `#step-1` to
  `#step-3` (a step too long for its spread continues on further leaves, which no hash names,
  since how many a step takes depends on the measured layout: ADR-0041), `#told`, `#history` (the newest crossings), `#history-<n>` (older
  spreads), `#past-<k>-step-<n>` and `#past-<k>-told` (re-reading the `k`th crossing, from 1)
  and `#end` (the run end). The run decides what a route may open (`client/src/book/route.ts`):
  a route it cannot open yet opens the nearest one it can, and the URL is rewritten to match, so
  the address always names the open spread; once the run has ended, only History, the
  re-readings and `#end` open. The crew pick has no route.
- Check the book at a phone's size as well as a desktop's: in Chromium's device toolbar
  (DevTools, Ctrl+Shift+M), set 844x390, landscape, which is where the compact layout takes
  over; then 1440x900, and one width between, such as 1280x720. At 390x844, upright, a note asks
  to turn the phone (`client/src/book/UprightNote.tsx`); it needs the toolbar's touch emulation, not
  just a narrow window. No text may be under 13px,
  nothing may spill off its page, and no block may scroll; a long step continues on its next leaf
  (its beats are packed from measured heights, `client/src/episode/pack.ts`, ADR-0042), and a
  beat once shown never moves. Long reading opens
  from a chip in a reading (the style kit's "Readings"); a crew member's marks and item and the
  Items and Rites & Customs entries are drawn both ways, whole and as a chip, and the book's
  container query shows the whole form on those pages, on the Resting place spread (*Heard of
  the road ahead*, each action's words) and on the Challenge (*What the crew know*) only on a book
  wider than 1100px, and elsewhere above the compact layout's 860px (`whole-only` and
  `compact-only` in `book.css`, ADR-0026); the Challenge's chosen rite's and custom's words sit in
  their slots, cut to a few lines, above 860px. A busy History entry is
  drawn both ways too (`client/src/history/Entry.tsx`): on a compact book it keeps its Gained
  and Lost lines cut to one line each and who stayed behind (past four such lines in all, who
  stayed behind is left to the chip, which counts them), and a *The whole crossing* Read chip
  beside *Read it again* opens it whole. Busy is a line count, not a measurement
  (`client/src/history/busy.ts`): each line reckoned by its characters at what a 722px book fits,
  more than six lines counting the resting place's rule as one, calibrated at 844x390 against the
  content's consequence sentences (71–100 characters, two or three lines each there); change it
  there if the History page's room or its type changes. *What the crew said* on the told page is
  reckoned the same way (`client/src/episode/said.ts`): written out beside the speakers' busts,
  and a chip on every book past twelve compact lines (a speaker counts at least the bust's two),
  since the crossing shares that page; the reckoning is calibrated at 844x390 and also checked
  at its brim (three speakers of about 150 characters) against the heaviest crossing from an 870px
  book to 1440x900. The book prints no page numbers.

### The run store on Postgres

Production keeps runs in Postgres (ADR-0046, `run/postgres_store.py`), development and most tests in
files. The tests both stores share, Postgres' own, and those of the table the owner's alerts count in
(`alerts/ledger.py`) need a local database and are skipped without one. Run them after touching a
store, that table or a run's shape:

```bash
docker compose up -d --wait     # postgres:17.11 on 127.0.0.1:5434, no password, data in memory
TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:5434/worlds_into_games_test server/venv/Scripts/pytest server/tests/test_run_store.py server/tests/test_run_postgres_store.py server/tests/test_alerts_ledger.py
docker compose down
```

Each test uses a schema of its own and drops it, and refuses a database whose name does not end in
`_test`. Never point it, or a development server, at the shared instance.

A new field on a stored run needs a default, or older runs no longer load; what a rollback does is in the
`_State` docstring in `run/state.py`.

### What the client knows of the server's answers

`client/src/api/types.ts` mirrors the server's views (`api/views/`) by hand: change both together.
`server/tests/test_api_samples.py` fails when the committed sample answers
(`client/src/testing/serverSamples.ts`) are behind the server. Write them with
`server/venv/Scripts/pytest server/tests/test_api_samples.py --write-samples`, then run
`npm run client:typecheck`, which fails where `types.ts` differs (ADR-0069).

A refused request answers in one of two shapes, both read by `problemsOf` in `client/src/api/client.ts`:
`{problems: [...]}` with 422 where the game's rules refuse a choice, `{detail: ...}` for everything else.

### What the client reads of a world

`worlds/<name>/generated/client.json` holds the catalogue, the game's own sentences, and the book's
title, look, colours and loop lengths, with every default filled in. It is generated from the world's files and
committed (ADR-0060). After a change to them, to the catalogue view or to a default in
`content/book.py`, write it again; `server/tests/test_client_files.py` fails until then:

```bash
npm run world -- build salt_caravan
```

It writes nothing for a world the server would refuse to start on (`run/playable.py` judges for both).
The client imports its build's world, one folder, as `@world` (`client/world/plugin.ts`), only in
`client/src/world/` and, for the sounds, in `client/src/audio/files.ts`, tests aside.
`client/tsconfig.app.json` points that name at Salt Caravan, so the type check holds the file's shape
to `world.ts`.

A picture is found by its name (ADR-0061): `<Picture of={{ kind: 'crew', id: 'halima' }} />` shows
`pictures/crew/halima.webp`, else `.png`, else `.svg`, and otherwise a drawing for a crew member
(`client/src/world/standIns.tsx`). To see the drawings in the book, play a copy of a world without its
`pictures/`.

The head of the game's page is the world's too: `client/world/head.ts` writes its lines, and the plugin puts
them at the marker in `client/play/index.html` and serves the icons and `share.jpg` from `world/` under the
build's own address (`/world/`, or for a further game of the site `/<its address>/world/`). The colours of the
world's look and its own over them stand there as well, over the palette in `client/src/index.css`. Where a
world of the paper look has colours of its own, `data-own-colours` on `<html>` has the book's shades of paper
mixed from them (the top of `book.css`). So a colour in the book is a variable, but for the shadows, the
cut-outs' outlines, the brass, the wax and the lanterns' glow, which are the same in every world of that look.

### The tools for a world

`npm run world -- new|check|prompts|build <name>` (`server/src/worlds_into_games/world_kit/`, started in the
server's venv by `scripts/world.mjs`). They are for someone who has never seen the code: they take plain
words and no flags, and a message says where a mistake is (file, line, the piece's id) and what to do.

- `new` writes the texts in `world_kit/template/`, each of which says what belongs in its place, and one
  challenge eight times. In the template, `@…@` marks what the tool fills in; the sentences in `book.yaml`
  come from `BookWords`. A new required field needs a line in the template: `server/tests/test_world_kit.py`
  plays a whole road on what `new` writes.
- `check` ends with 1 only for what stops the game. Its wording of a mistake in a file is the loader's
  (`content/reading.py`, `PATTERNS` in `content/fields.py`), which the server prints too.
- `world_kit/assets.py` lists every picture and sound the game looks for, with its size and what is shown
  without it. A new kind of picture or sound in the client needs its line there: tests on both sides hold
  the list to Salt Caravan's files.
- `prompts` writes `worlds/<name>/prompts.md`, which git ignores. No tool calls a service that makes pictures
  or sounds.

### Another setting

A setting is one folder in `worlds/` (ADR-0052, ADR-0059); `README.md` lists its files.
`worlds/site.json` lists the games of the owner's site, which a server holds together, each run staying in
its own world (ADR-0064), and the client is built once for each (`client/build.mjs`, ADR-0065).
`SETTING=<folder>` gives one world's game alone, for the server and for the client's dev server and build: set
it for both, as `npm run dev -- <mode> <world>` does. A game enters `site.json` once it is finished
(`test_world_kit.py`), with two rewrites and a cache header in `render.yaml` and its run's key on the privacy page. A server installed as a package finds `worlds/` through `WORLDS_DIR`.

- The server refuses to start on a setting that is broken or too small. It checks each file, then the
  references between them, then the size and the example together, and names every problem of the
  first check that fails. A run needs 8 challenges, 5 crew, 2 resting places of which one offers a
  tend, 2 rites, 2 customs and a stance (`run.roll.shortages`), and an `example.yaml` may name only
  stances the world has. Without an `example.yaml` it starts with a warning.
- What the server enforces is stated in `arbiter/prompt.py`; a setting's texts go into fixed places
  there. The limits are in `arbiter/limits.py`; the prompt and the answer form take their numbers from it.
  `guidance.md`'s four headings are fixed, and its introduction is never sent.
- What a world calls its rites and customs is in `setting.yaml`, for the judge and the player alike; code, files
  and ids keep the two words. The answer's form is `episode_form(setting.words)`, never `Episode` (ADR-0068).
- `book.yaml` never reaches the arbiter and stays out of the content hash, so rewording the book marks no
  stored run as rolled on other content (`content/book.py`, which holds every default).
- `look:` in `book.yaml` names a folder of `client/src/looks/`, and a build takes in that one alone, as `@look`
  (ADR-0066). For another look, add its name and colours to `content/book.py` (`LookName`, `LOOK_COLOURS`),
  its picture style to `world_kit/prompts.py` (`_STYLES`), the browser bar's colour to `client/world/head.ts`
  (`DESK_COLOUR`), to `client/world/plugin.ts` (`MIXES_ITS_SHADES`) only if its papers are mixed from a world's own
  colours, and a folder whose `index.ts` imports its fonts and styles and exports `outlines` and `faces`, the addresses
  of the two fonts a kept story is set in (ADR-0071; held by `client/src/looks/looks.test.ts`). Its words take
  their colour from the paper they lie on (ADR-0067), and its faces are set no wider than IM Fell, since
  `episode/said.ts` and `history/busy.ts` count characters to a line. `client/src/looks/poster/` shows how;
  `client/src/looks/contrast.test.ts` measures every look that has a `grounds.css`, in the colours of each
  world that wears it; a look without one fails the test unless `NOT_MEASURED` names it, as it does `paper`.
  A look with no entry in `DESK_COLOUR` fails the build.
- Where a page can't be drawn, `client/src/book/BookBoundary.tsx` stands in the book's place. Its words are in
  the client and name no world, since what broke may be the world's own words.
- That a second world works, and that nothing of Salt Caravan's shows in it, is tested on the heist
  (`worlds/long_weekend/`): its judge's prompts in
  `server/tests/test_other_setting.py`, both worlds' whole roads on one server in `test_api_worlds.py`, its
  pages in the client's `*.otherworld.test.*`, and what its build holds in `client/world/build.test.ts`. The
  simulation harness plays any world of the site (`--world`).

The exact text the arbiter and the grader are sent on Salt Caravan is held in
`server/tests/fixtures/prompt/`. After a change that is meant to change it,
`test_prompt_snapshots.py` fails and names the temporary file that holds the new text: copy it over
the held one, set `PROMPT_VERSION_HELD`, and have it measured in a bake-off run before release.

### A live run

The first run on the live arbiter is the owner's, on his machine, since the key never reaches a
session. With `OPENAI_API_KEY` in `server/.env`, `npm run dev` starts the server and the client
together, loading that file into the server's environment (a variable already set in the shell
wins), and stops both on Ctrl+C. To start the server alone, use the dotenv runner, with the Windows quoting the bake-off's
"Commands" below explain, then the client as usual, and play a road. One road of 8 thresholds
should cost about one cent.

```bash
server/venv/Scripts/dotenv -f server/.env run -- 'server\venv\Scripts\uvicorn.exe' worlds_into_games.api.app:app --app-dir server/src
```

- **The cap.** `RUN_SPEND_CAP_USD` (default `0.10`, about eleven times that) is what one run may
  spend: once its recorded spend reaches it, Set out answers 409 *This run has used up its
  allowance of stories. Begin a new run in Settings.* A threshold already being told finishes, so a run overshoots by at most one
  threshold's attempts. A call that reported no usage counts as `UNREPORTED_CALL_USD`
  (`run/state.py`) against the cap, and as nothing in the dollars logged.
- **The log.** Each threshold logs its calls and spend with the run's total so far; a run that
  ends, however it ends, logs one line to read at the end:
  `Run <id> ended (<arrived | too-few-walk | left>) after <n> threshold(s): <calls> call(s),
  $<dollars>, <unreported> unreported`. Unreported calls make the dollars a lower bound.

### Adding or updating a dependency

`server/pyproject.toml` keeps `>=` ranges; installs come from the pinned lock files. Add the
dependency to `pyproject.toml`, then recompile the runtime lock first and constrain the dev lock to
it, and reinstall:

```bash
server/venv/Scripts/pip-compile -q -o server/requirements.txt server/pyproject.toml
server/venv/Scripts/pip-compile -q --extra dev -c server/requirements.txt -o server/requirements-dev.txt server/pyproject.toml
server/venv/Scripts/pip install -r server/requirements-dev.txt
server/venv/Scripts/pip install --no-deps -e server
```

pip-compile resolves for the platform it runs on. A lock compiled on Windows carries `colorama`,
`tzdata` and `win32-setctime`, which install harmlessly on Linux. What a package needs on Linux alone it
leaves out, and Render then installs that unpinned: `uvicorn[standard]` did so with `uvloop`, so `uvicorn` is
named without its extra. Look for such a marker before adding a package with extras.

GitHub reports known vulnerabilities in both lock files (the repository's Security tab, "Dependabot").

## Client

```bash
npm run client:typecheck    # TypeScript only
npm run client:build        # TypeScript check + production build into client/dist
```

`client/package-lock.json` is the lock; a clean install from it is `npm --prefix client ci`.

`vitest` is on 5.x rather than the scaffold's 4.x: with `^4.1.0`, npm 10.9 crashed while
resolving vitest's optional peers (`Cannot read properties of null (reading 'edgesOut')`).

Client tests run on the owner's site with its first game, whatever `SETTING` the shell has, and those named
`*.otherworld.test.*` on the heist's game alone (`client/vitest.config.ts`).

Client tests run in Node by default. A test of a hook renders it with `@testing-library/react`'s
`renderHook` under jsdom, opted into per file with a first line `// @vitest-environment jsdom`
(`api/useRun.test.ts`, `episode/useReader.hook.test.ts`); jsdom lays nothing out and plays no
page turn, so measures are reported by hand there.

Fonts are self-hosted from pinned `@fontsource` packages, and Vite bundles their files into
`dist/assets`. The game's faces come with the world's look (`client/src/looks/`): IM Fell with paper, Spectral
and Staatliches with the poster. The overview's and the legal pages' (Gabarito, Rethink Sans, Fira Code) are in
`client/src/site/site.css`.

### The pages before the game

`client/index.html`, `client/imprint/index.html` and `client/privacy/index.html` are plain HTML, with
their styles and small scripts in `client/src/site/` and no React. They are only in the site's build, with
its first game; a game alone has a first page that leads to it (`client/world/around.ts`). A new page needs its entry in
`client/vite.config.ts` and two rewrites in `render.yaml`.

`client/src/site/promises.test.ts` holds what the pages promise: the legal pages are linked everywhere,
the privacy page names every `localStorage` entry the code uses, nothing is loaded from another origin and
only Pirsch is sent anything, and the postal address and the email stand nowhere in plain text. In the pages they
are encoded, and `contact.ts` writes them out in the browser.

### The link preview

What a shared link shows is in the `<head>` of the overview, and for the game in the world's `book.yaml`. The
site's games have its name and host there (`client/world/site.ts`), a game alone its own title and `host`.
The overview shows `client/public/og.jpg`, a picture of `client/og.html`, which the build leaves out: after
a change to it, open it on the dev server in a window of 1200 by 630 and save a JPEG screenshot (quality
88). Each game shows its world's own `pictures/share.jpg`, with the game's name on it, made the same way from
`client/share/<world>.html` (`/share/<world>.html` on the dev server) and described in `book.yaml`'s
`share_alt`. Chat apps keep a preview they have fetched, so a new picture shows late in old conversations.

### Sound

A world's sounds are in its `sounds/`, found by name (`client/src/audio/files.ts`): `crew/<id>.mp3`,
`encounters/<challenge id>.mp3`, `set-out.mp3`, and the loops `music/road.mp3`, `music/reading.mp3` and
`music/background.mp3`. What isn't there is silent. The sounds of the book itself (a page turned, a
choice, what was gained or lost) are the engine's, in `client/src/audio/shared/`.

A loop can be any mp3: where `book.yaml` gives it no `seconds`, the player blends its last two seconds
into its first (ADR-0063). Salt Caravan's are
made the longer way below, with their lengths in its `book.yaml`, and play to the sample as composed.

The masters of Salt Caravan's sounds and the book's are the owner's, in `DOCS/2026-12-28_sound/` on his
machine. Effects are copied as they are, but for five that measured too weak against the music: `page-turn` (`-af volume=6dB`), `idir` (5dB), `selma`
(3.5dB), `wadi-wedding` (3dB), and `grave`, all bass and so silent on a phone's speaker, which carries
overtones of itself:

```bash
ffmpeg -i outcome_grave.mp3 -filter_complex "[0:a]asplit=2[dry][w];[w]volume=20dB,asoftclip=type=tanh,highpass=f=350,highpass=f=350,lowpass=f=2500,volume=1dB[h];[dry]volume=2dB[d];[d][h]amix=inputs=2:normalize=0[out]" -map "[out]" -map_metadata -1 -c:a libmp3lame -b:a 128k grave.mp3
```

A loop with a length is encoded with half a second of itself at each end (ADR-0057):

```bash
ffmpeg -i music-c_caravan-of-nights.wav -filter_complex "[0:a]asplit=3[a][b][c];[a]atrim=start_sample=3001813,asetpts=PTS-STARTPTS[tail];[b]anull[body];[c]atrim=end_sample=22050,asetpts=PTS-STARTPTS[head];[tail][body][head]concat=n=3:v=0:a=1[out]" -map "[out]" -map_metadata -1 -c:a libmp3lame -b:a 96k road.mp3
```

`start_sample` is the master's length in samples (at 44.1 kHz) minus 22050, and the loop's `seconds` in
`book.yaml` is that length divided by 44100; `npm run world -- build` then writes it for the client:

| Loop | Master | Samples | `start_sample` | Seconds |
|---|---|---|---|---|
| `road` | `caravan-of-nights` | 3,023,863 | 3001813 | 68.568322 |
| `reading` | `thousand-and-one` | 3,028,983 | 3006933 | 68.684422 |
| `background` (add `-ac 1`, `-b:a 64k`) | `wind` | 1,102,511 | 1080461 | 25.000249 |

A loop plays as loud as its file is: Salt Caravan's wind measures about 15 dB below its music, and at
25 dB below was not heard. When an effect plays is in `moments.ts` and `pacing.ts`, which track in `track.ts`. In a browser, sound starts with the first click
or key press.

## Arbiter bake-off

`python -m worlds_into_games.evals` runs the arbiter (`arbiter.resolve_encounter`, the code the game
uses) across model arms over the eval cases in `server/src/worlds_into_games/evals/data/cases/`, and
scores the results against the gates in `evals/gates.py` (`evals/scoring.py` builds the figures,
`evals/scores.py` holds the `scores.json` models).

### What the gates judge

There is no grade (ADR-0005). Each case expects, per turn, a list of acceptable picks: kinds
(`good`, `bad`, `grave`, `none`) or entry ids from that case's own encounter list. Gates 1-4 judge
the picks the server kept over the encounter, the turns' order ignored (ADR-0006, ADR-0007), since
the player sees only what was gained and lost:

- **Accuracy:** a call is accepted when its three picks fit the three turns' expectations in some
  order; a case hits when more than half its answered calls are accepted; 85% of the scored cases
  must hit, and no anchor's modal multiset may fit its expectation only with a wide swing (grave
  against good). The per-turn acceptance is reported and gates nothing.
- **Consistency:** judged on each call's outcome over the encounter, in any order, as the owner
  decided in "Steady enough" (`concept/decisions.md`): two calls end the same way when their
  losses (bad and grave picks) match and their goods differ by at most one, and a case is steady
  when one such outcome holds 4 in 5 of the answered calls (`evals/outcomes.py`, ADR-0009).
  `STEADY_CASE_SHARE` in `evals/gates.py` is the share of scored cases that must be steady, **the
  owner's bar**: 80%, the agent's starting value for his "some variance is OK". A case with a
  grave pick in some ok calls and not in others fails the gate whatever the bar. Steadiness by
  kinds alone (one modal kind multiset, the rule before the slack) and per turn are still
  reported in `scores.json` and the summary, and gate nothing.
- **Rewording** compares the members' modal outcomes (the same losses, typical goods within one);
  **grandiosity** compares mean kind ranks, and its 0.25 threshold is provisional, carried over
  from the grade scale; a weak plan's grand twin fails it when its modal multiset ranks above the
  plain case's at some place (per turn: reported only).
- **Invented pieces (gate 5)** follow the owner's "Invented details tolerated": at most 2% of the
  ok episodes may hold an invention the server dropped, and none whose drop changed a gain or
  loss. The server judges that where it drops the invention and records it
  (`CorrectionRecord.moved_outcome`); a run folder from before 2026-11-24's round 5 lacks it, so
  rescoring one with an invention leaves gate 5 `untested` (ADR-0014).
- **Corrections:** the summary's table counts the server's real repairs; `liability_merged` (a
  member's own trait named beside them) is bookkeeping, on a line of its own (ADR-0008); the
  repairs short of an invention (`liability_as_piece`, `misplaced_id`, `bad_picture`,
  `invalid_consequence`) are counted beside gate 5, not gated. The `stale_spent` kind went with
  Spent (ADR-0029): a run folder from before 2026-11-28 rescores against the changed content and
  cases, with a warning, so its scores do not compare with a new run's.
- **Crossings the evals' tables doubt**, reported and gating nothing: the game takes each crossing
  as the arbiter claims it, and `evals/crossings.py` holds the bake-off's own tables of what a
  cost acts through and of a line only the met ask opens; scoring counts the crossings and graves
  they doubt when given the run's encounters, as `run` and `score` do (ADR-0013). A new item that
  is such a thing, or a new cost that needs one, goes into those tables by hand.

Run folders from the grade era (before 2026-11-24) cannot be rescored: `score` refuses their
`calls.jsonl`. Their measured tokens still feed `--projection-from`.

### Keys and spending

Keys come from the process environment. The owner keeps them in `server/.env` and loads them with
the python-dotenv CLI; agents never open that file. Every arm runs on OpenAI and needs only
`OPENAI_API_KEY`: there is no backup model on another provider (ADR-0012).

Every `run` prints a cost projection first. A paid run stops there unless `--yes` is given. It also
refuses to start in two cases:

- any arm or grader model has no price in `COST_PER_MILLION`;
- the projection exceeds `--max-usd` (default $5).

During the run, each call reserves its worst case (input estimate plus the full output cap)
against the cap before it starts. Once the cap refuses one call, no further call starts.

### Commands

```bash
# Dry run on a fake model: no key, no cost.
server/venv/Scripts/python -m worlds_into_games.evals run --dry-run --grader

# Paid runs: drop --yes first to see the projection only. The owner runs these on his Windows
# machine (agents cannot load server/.env; cloud sessions have no key and run none). Luna arms
# only: Sol is beyond what the game can afford. On Windows the dotenv runner needs the python
# path after `--` with backslashes and `.exe`, quoted; with forward slashes it answers
# "Command not found".
# Smoke run: one case, one repeat.
server/venv/Scripts/dotenv -f server/.env run -- 'server\venv\Scripts\python.exe' -m worlds_into_games.evals run --arms luna-low luna-medium luna-high --cases seven-ropes-iron-down-the-shaft --repeats 1 --label smoke --max-usd 1 --yes

# Full run, projected from the smoke run's measured output tokens.
server/venv/Scripts/dotenv -f server/.env run -- 'server\venv\Scripts\python.exe' -m worlds_into_games.evals run --arms luna-low luna-medium luna-high --projection-from server/eval-results/<smoke folder> --label full --yes

# Luna at low effort alone, the one arm inside the 15-second wait to the first beat
# (concept/decisions.md), projected from the latest luna-low run's measured output.
server/venv/Scripts/dotenv -f server/.env run -- 'server\venv\Scripts\python.exe' -m worlds_into_games.evals run --arms luna-low --projection-from server/eval-results/<latest luna-low folder> --label luna-low --yes

# Targeted rerun: chosen cases at more repeats, ids by spaces or commas. Name each rewording or
# grandiosity twin by its own id; --reword-repeats sets the rewordings' calls.
server/venv/Scripts/dotenv -f server/.env run -- 'server\venv\Scripts\python.exe' -m worlds_into_games.evals run --arms luna-low --cases <case>,<case> --repeats 10 --reword-repeats 10 --projection-from server/eval-results/<latest luna-low folder> --label luna-low-targeted --yes

# Tier check: the Sol arm on the cases Luna missed only, as a diagnostic (never a game arm).
server/venv/Scripts/dotenv -f server/.env run -- 'server\venv\Scripts\python.exe' -m worlds_into_games.evals run --arms sol-medium --cases <missed case ids> --label sol-misses --max-usd 1 --yes

# Re-score a run folder; tally the owner's filled blind/ratings.csv.
server/venv/Scripts/python -m worlds_into_games.evals score server/eval-results/<run folder>
server/venv/Scripts/python -m worlds_into_games.evals blind-score server/eval-results/<run folder>

# Sample episodes for the owner, as a player reads them (no ids, no judgement): a spread by how
# they end, one per challenge where possible; DOCS/ is gitignored.
server/venv/Scripts/python -m worlds_into_games.evals samples server/eval-results/<run folder> --out DOCS/<YYYY-MM-DD>_sample-episodes.md
```

### Grading

When the bake-off is run from a Claude Code session, Claude Code grades the episodes itself,
reading the run folder, and `--grader` is left off. Only an unattended run outside Claude Code uses
`--grader` (Sol at high effort). The owner's choice, 2026-11-23.

### Results

Results go to `server/eval-results/<YYYY-MM-DD_HHMM>_<label>/`, which is gitignored:

- `meta.json` holds the arms, model ids, prompt version, content and case hashes, prices and the
  projection;
- `calls.jsonl` holds every call's tokens, cost and latency (first token, which may be reasoning;
  first visible text; first beat; total);
- the scored output is `scores.json`, `summary.md` (gate table, ranking, spend per arm, cost per
  encounter and per 15-encounter game run), `grader.jsonl` and `blind/` for the owner's blind
  prose ratings.

### Changing arms, prices and cases

- **A new arm** on an existing model and effort label is one line in `evals/arms.py`.
- **A new effort label** also needs its reasoning-token assumption in `evals/cost.py`, or the
  projection refuses the run.
- **A new model** needs:
  - a tier entry in `engine/llm.py`'s `MODEL_CONFIG` (arms address models by tier; no tier is
    free today), and, on another provider, that provider's member in `Provider` and its build in
    `get_chat_model`;
  - a verified price in `engine/cost.py`'s `COST_PER_MILLION`, with its source and the date checked.
- **The cases' expectations** are the agent's draft, marked "Draft expectation:", for the owner to
  review. Those changed after an earlier paid run say so, with the reason, at the end of their
  `why`. An id in an expectation must be on that case's encounter list (the challenge's core
  entries plus its rolled variants'), or the cases refuse to load.
