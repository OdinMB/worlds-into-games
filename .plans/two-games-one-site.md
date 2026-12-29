---
plan-id: two-games-one-site
title: Salt Caravan and The Long Weekend run on one site and one server, and the overview starts and shows both
status: approved
created: 2026-12-29
author: claude-code (AI)
repo: OdinMB/worlds-into-games
themes: [handover]
decisions:
  - id: ADR-0064
    title: Both games run on one site and one server, and each run names its world
    status: proposed
    context: The owner wants the overview to start two games, while a server plays one world and a stored run does not say which.
    decision: The server holds every world the site presents; a run keeps its world's name, one without a name is Salt Caravan's, and each game's run has its own key in the browser.
  - id: ADR-0065
    title: Each game is a build of its own, and only a build without SETTING is the owner's site
    status: proposed
    context: A client build holds one world, and a stranger's build must carry neither the overview nor the owner's legal pages, host or visit count.
    decision: Without SETTING the site is built, one Vite build per game listed in worlds/site.json, merged into one folder; with SETTING that world's game is built alone. Replaces the stub ADR-0062.
type: feature
complexity: complex
---

# Two games, one site

Confirmed by Odin Mühlenbein on 2026-12-29: every decision this plan states.

Amends `.plans/complete-worlds.md` ("the first plan" below) and wins over it where they differ.

## Problem

The owner, 2026-12-29: "In the overview page, we'll need buttons for starting both games, and
examples/imagery from both as well." The first plan makes the heist a full world, but its server plays one
world, its client build holds one, both games would share one place for the browser's run, and ADR-0062
leaves the legal pages out of every world but Salt Caravan's.

## Approach

One address, one server, one database. Salt Caravan stays at `/play/`; the heist is at `/long-weekend/`.
Nothing a player sees changes until the last milestone, D, whose one push puts the heist online.
Everything before it can go to `main` at any time after the first deploy.

All decisions below are the agent's. The two buttons and the examples from both games are the owner's.

### Hosting (ADR-0064)

| | One site, one server (chosen) | A second site and server |
|---|---|---|
| Waking (Render's free plan, about a minute) | the overview wakes the one server for both games | a second server to wake, for whoever changes games |
| Free hours, 750 a month for the whole workspace | used once | used twice while both are awake |
| Imprint, privacy page, visit count | one of each | a second set to keep alike, or links across sites |
| Database | same table, no migration | a second login or schema, and connections from the shared few |
| Code | runs, routes and tellings learn which world they are in | little on the server; a second blueprint |

**What it gives up:** a failure or a bad deploy stops both games; both share the limit of 5,000 stored runs
and the owner's alert counts; the server reads two worlds each time it wakes; the heist has no address of
its own. *Also rejected:* two sites on one server, which needs the legal pages twice and calls across
origins.

### Which games the site has

One file, `worlds/site.json`, read by the server and by the client's build:
`[{ "world": "salt_caravan", "path": "/play/" }]`, and from D also
`{ "world": "long_weekend", "path": "/long-weekend/" }`. It counts only where `SETTING` is not set. A
copied world does not carry it along, which is why ADR-0062 kept such a mark out of `book.yaml`.

### How the server holds two worlds

- `SETTING` set: that world alone, as today. Not set: the worlds of `site.json`. Nobody types a new
  variable into Render. Each must be playable, or the server does not start, and Render keeps the last
  good one running.
- `RunState.world: str`, by default `salt_caravan`, and **left out of the stored JSON when it is that**
  (Pydantic's `exclude_if`). So old runs load, Salt Caravan's go on being stored as today, an older server
  can still read them after a rollback, and no SQL is needed. The default is a constant of its own in
  `run/state.py`, which never follows a change of `DEFAULT_SETTING`. A development run saved earlier under
  another `SETTING` then counts as Salt Caravan's and is refused.
- A new run's world comes as a query parameter, `POST /api/runs?world=long_weekend`. A server from before
  this change ignores it, where a new field in the body would be refused while site and server deploy one
  after the other. Without it, the server's first world: that is what a page opened before the deploy
  sends. A world the server does not hold answers 404, *This game is not ready yet. Try again in a few
  minutes.*, which covers the minutes in which the new page is up and the new server is not.
- Every route that loads a run takes the world from it, and answers 409 where the server does not hold
  that world, as for a run on lost content. Following a telling loads no run and stays as it is.
- The warning about a run rolled on other content moves out of the stores, which no longer know one
  content, to where the run's world is looked up.
- Unchanged: the limit on stored runs (one table; the refusal is in each world's words), the spend cap per
  run, and the alerts. "A run was started" counts both games together, since a push holds fixed words
  (ADR-0054); Simple Analytics tells the pages apart by their address.
- Once D is out, the server is never rolled back to a version from before A: it would start a Salt
  Caravan run for a heist player. `.context/deployment.md` says so.

### How the client builds two games (ADR-0065)

**One Vite build per game**, each with its own `@world`. A game cannot load the other's pictures, sounds,
words or colours, because its build never sees them. A stranger's game is the same build without the site.

| Build | Holds |
|---|---|
| no `SETTING`, first game | overview, legal pages, `client/public/`, the game at `/play/`, as today |
| no `SETTING`, each further game | the game alone in its folder: Vite's `base` is its path, output in `dist/<path>`, its page moved from `play/index.html` to that folder's `index.html` |
| `SETTING=<any world>`, Salt Caravan and the heist included | that game alone at `/play/`, a first page that leads there, a link to the source code, no overview, legal page, owner's host or visit count |

- Games of the site have the links to the overview and the legal pages, the visit count, and the site's
  name and host in their link previews. Salt Caravan's `book.yaml` loses its `host`, so the host stands
  only in the client's configuration; a stranger's world still sets its own.
- *Rejected:* one build in which each page picks its world. It would show both games under `npm run dev`
  and need no build script, but each game would carry the other's texts, or every module that reads the
  world would have to wait for it, and only tests would keep the worlds apart. *Rejected:* keeping
  ADR-0062's constant naming the site's world: a stranger who hosts the heist as it comes would show the
  owner's legal links.
- **Costs:** who plays both games downloads the engine and its fonts twice. `npm run dev` shows one game
  at a time; from the overview there, the other game's button opens a line that says: *Start this game
  with `npm run dev -- rehearsal long_weekend`.* The whole site can be looked at with
  `npm run client:build`, then `npm --prefix client run preview`.

### What the browser keeps

The run's key is the world's name with hyphens: `salt-caravan.run`, exactly today's, and
`long-weekend.run`. Pace and sound stay `salt-caravan.pace` and `salt-caravan.sound` for every world: a
player wants them alike in both games, and renaming them would lose what players have set. The privacy
page and its date change in D, in the commit that first lets the site store the new key.

### The overview

Look, structure, colours, tone and claims stay. Every button is a plain link, and all examples show
without JavaScript, as today. Final words follow the heist's finished texts.

| Place | Today | Then |
|---|---|---|
| First screen and end, buttons | *Play the demo* | *Play Salt Caravan* and *Play The Long Weekend*, equal in weight, beside the GitHub link; with a run, *Back to your caravan* / *Back to your heist*, each for its own game |
| First screen, `description`, `og:description` | "a small game to try" | "two small games to try"; "this is one exploration of it" stays |
| Yellow band | one picture, *Salt Caravan tries this out* | *Two small games try this out*: two cards, each with its set-out picture, name, one sentence and button; below, "They are only two possible worlds: yours could be a starship or a school play." |
| *One situation, judged two ways* | wedding, well, salt crust | wedding and well stay, the salt crust goes, two from the heist come: four tabs, each scene labelled with its game |
| World rules | three of the desert's | two from each game, labelled |
| *The same words mean different things* | Musa in two scenes | stays, labelled Salt Caravan |
| *What the crew said afterwards* | three from the desert | Musa and Halima, and two of the heist's crew with their portraits |
| *You give up certainty* | "One scene, played five times" | "One scene of Salt Caravan, played five times" |
| End, words | *The demo is one world. Try it with yours.* | *Two worlds so far. Try it with yours.* "Behind both games is one engine …"; "Add pictures, music and sounds when you have them; the game plays without." |
| Source line | "test runs of the demo" | "test runs of both games" |
| Footer, on all three pages | "Salt Caravan, an experiment by" | "Worlds into Games, an experiment by" |
| `og.jpg` | the caravan | both crews, drawn from `og.html`; Salt Caravan's own preview keeps today's picture |

With only one recorded heist scene worth showing, the page has three tabs. An example is never written to
fill a place.

## Order and gates

| Step | Needs |
|---|---|
| First plan's 7 | under way |
| **A**, then **B** in place of the first plan's 8 | nothing more |
| First plan's 9 to 12, as amended below | A, B |
| Heist's texts grow (first plan, extension, step 2) | 9, 10 |
| **C** records live judgments | the texts final; 11; the owner's key |
| Art style, then pictures and sounds (extension, steps 3 and 4), `icon.png` and `share.jpg` included | the owner's yes to the cost |
| **D** changes the overview and puts the heist online | all of the above; the first deploy done; the owner has played the heist and seen the page |

**The gate is a test:** every world in `site.json` has every picture and sound its content can show, an
`example.yaml` and no `TO WRITE`. The heist cannot be added before it is finished. A second test holds
that the overview links exactly the games in `site.json`, so neither can come without the other.

### Changes to the first plan's milestones

Whoever carries out A makes these edits in `complete-worlds.md`, once the agent working on it is done.

- **7** stays as built; B changes `head.ts`, `plugin.ts` and Salt Caravan's `host` (the table there).
- **8 is replaced by B.** The stub ADR-0062 becomes `rejected`, "replaced by ADR-0065 in
  `two-games-one-site.md`", and the extension's "Open" paragraph is settled by this plan.
- **9** stays, with these changes: the heist's `book.yaml` has no `host`; the two vitest projects are
  `buildFor({})` and `buildFor({ SETTING: 'long_weekend' })`; the leak test excepts only
  `salt-caravan.pace` and `salt-caravan.sound`, no longer the run's key; `build.test.ts` also builds the
  site, and the API's test with two worlds moves to the heist (Tests, below).
- **10** stays. Its test that a world's files are exactly its assets runs over the worlds of `site.json`
  and also asks for an `example.yaml` and no `TO WRITE`: this is the gate. `icon.ico` and
  `icon-touch.png` are optional.
- **11** stays, `npm run dev -- <mode> <world>` included. One change: with no world named and none in the
  shell, neither side gets a `SETTING`. The client then shows the overview and Salt Caravan, whose folder
  is the one built and watched.
- **12** stays, with these changes: the README says that `SETTING` on both services gives a game alone;
  the log gets ADR-0064 and ADR-0065 in A and B, not ADR-0062; `concept/decisions.md` also records the
  owner's request for both games in his words. Its sentence for the overview's end stays; D keeps it.

ADR-0064 and ADR-0065 say which parts of ADR-0052 (one setting per server), ADR-0056 (one build, four
entries) and ADR-0060 (`SETTING` chooses the client's world) they replace, as ADR-0059 did.

## Changes

`PKG` is `server/src/worlds_into_games`. Each milestone ends as the first plan's do: all tests, linters,
pyright and the client build green, and every line of `CLAUDE.md`, `README.md` and `.context/` that it
makes untrue changed in the same commit.

### Milestone A: the server plays several worlds (medium)

`scripts/write_catalogue.py`, which the first plan's milestone 3 left to be deleted, has to be gone first.

| File | Change |
|---|---|
| `worlds/site.json` (new) | Salt Caravan only, for now. |
| `PKG/settings.py`, `server/env.example` | `Settings.setting` is None where `SETTING` is not set. `DEFAULT_SETTING` stays, for the bake-off, harness and tests. |
| `PKG/content/loader.py` | `site_worlds(worlds_dir)`: the names in `site.json`. |
| `PKG/content/setting.py` | `Setting.name`, the folder's name, which `read_setting` is already given. |
| `PKG/run/state.py`, `run/roll.py` | `RunState.world`; `new_run` sets it from `content.setting.name`. |
| `PKG/run/store.py`, `file_store.py`, `postgres_store.py` | No `content_hash` any more. |
| `PKG/api/app.py` | Loads each world into a dict by name; `AppParts.content` becomes `worlds`; the app's state holds `worlds`. |
| `PKG/api/loaded_run.py` (new) | *Responsibility:* a stored run with its world's content, or the refusal. *Exports:* `load_run`, `load_current`, `load_open`, each returning both. Moved out of `runs.py`, with the 409 for a world not held and the content warning. |
| `PKG/api/runs.py` | `get_world` (the query parameter) for starting a run and for the catalogue; every other route, `read_past` included, gets the content from `loaded_run`. |
| `PKG/api/tellings.py` | The constructor takes the worlds; `start` and `_finish` look up the run's. |
| `harness/roads.py`, `server/tests/` | The new signatures. |

Measure the server's start with one world and with two (a copied world will do). If the second adds more
than a second on the owner's machine, read YAML with PyYAML's C loader in `content/reading.py`, since
Render's free instance is much slower.

### Milestone B: one build per game (medium; replaces the first plan's 8)

| File | Change |
|---|---|
| `client/world/site.ts` (new) | *Responsibility:* which build is asked for. *Exports:* `GAMES` (from `site.json`), `PUBLIC_HOST`, `buildFor(env)`: world, base, page address, the site's name and host or null, and whether its pages are built here. Pure. `SETTING` gives a game alone; `SITE_GAME`, one entry of the list as JSON, a further game of the site; neither, the first game with the pages. |
| `client/build.mjs` (new) | *Responsibility:* build what `dist` holds. *Exports:* `buildAll(games, outDir)`. Runs `vite build` as a process of its own, with `NODE_ENV=production`, once with `SETTING`, else once per game; the first empties the folder; then moves each further game's page. `npm run build` calls it after `tsc -b`. |
| `client/vite.config.ts` | Inputs, `publicDir`, `base` and the defines `WITH_SITE`, `WORLD` and `PUBLIC_HOST` from `buildFor`. |
| `client/world/plugin.ts` | Takes that build in place of a name; `/world/` files under its `base`; the site's name only where there is a site. |
| `client/world/around.ts` (new) | *Responsibility:* what answers at the addresses around a game. *Exports:* `around(build)`, a plugin: the first page of a game alone, and in dev the line at another game's address. |
| `client/world/head.ts` | `playHead` is given host, page address and base in place of its fixed `/play/` and `/world/`. |
| `worlds/salt_caravan/book.yaml`, `generated/client.json` | Without `host`. |
| `client/src/settings/SiteLinks.tsx`, `client/src/analytics.ts` | One link to the source, and no count, without the site. |
| `client/src/api/ownRun.ts` | `runKey(world)`; the three functions take a world, by default the build's. |
| `client/src/api/client.ts` | `startRun` adds `?world=`. |
| `client/src/site/promises.test.ts`, `client/world/head.test.ts`, `plugin.test.ts` | The keys kept are the two fixed ones and `runKey` of each game in `site.json`; the host comes from `site.ts`, no longer from the text of `vite.config.ts`; the new arguments. |

### Milestone C: recorded judgments of the heist (small; the owner plays)

1. The agent writes the owner a list, in chat: for each of the eight challenges, who to send, how, and
   what might surprise (a flaw that could help, a strength that could hurt).
2. The owner plays three roads with `npm run dev -- live long_weekend`: 24 judgments, about 3 US cents, of
   the 10 he has agreed to. These are the live test runs of the first plan's extension. Meanwhile a
   throwaway script of the agent's copies every saved state of `server/runs/`: the last file alone does not
   say what each member held at an earlier Set out.
3. From these the agent proposes two scenes and two lines of what the crew said; the owner picks.
4. The picked runs' files go to the `-pm` repository, `artifacts/recorded-runs/`, by date. The comment at
   the top of `client/index.html` names the date and run of each quote, as it does for Salt Caravan's.
5. If none of the 24 shows a point as clearly as the wedding does, the owner plays two more roads, then
   decides.

A scene whose texts change afterwards is recorded again.

### Milestone D: the overview, and the heist goes online (medium; one commit, one push)

| File | Change |
|---|---|
| `worlds/site.json`, `render.yaml` | The heist, and the two rewrites of `/long-weekend`. |
| `client/index.html`, `client/src/site/overview.css` | The table above. The band's cards stand side by side, one below the other up to 860 px. Buttons carry `data-play="<world>"` and `data-back="<words>"`. |
| `client/src/site/overview.ts` | Each button asks for its own game's run, and keeps its written words where there is none. |
| `client/public/overview/` | The heist's set-out, two challenges and two portraits; `white-crust.webp` and `nour.webp` go. |
| `client/og.html`, `client/public/og.jpg` | Both crews. |
| `client/privacy/index.html` | Up to four entries, `long-weekend.run` among them; pace and sound count for both games; a stored run says which game it is; visits to the overview and both games are counted; title, way back, footer, date. |
| `client/imprint/index.html` | "Both games are open source"; title, way back, footer. |
| `README.md`, `CLAUDE.md`, `.context/deployment.md`, `concept/decisions.md` | Two games, their addresses and keys; *Play the demo* replaced, on the owner's request. |

By hand, before the push: each quote of the heist's against its recorded run; both games and the overview
in `vite preview` at 1440x900, 844x390 and 390x844, with and without JavaScript; the "tenth of a cent" on
the page against the heist's logged costs. After it: both addresses with and without the last slash, both
link previews, a Salt Caravan run begun before the deploy, and one run in each game side by side.

## Tests

- **Runs and worlds** (A): a stored run without a world is Salt Caravan's; Salt Caravan's JSON has no
  `world`, another world's has it and loads back.
- **API, one server with two worlds** (A, on the night ferry; from the first plan's 9 on the heist): a run
  started in each goes to a told story in its world's words, and with the heist also with its own crew
  only; no parameter starts the first world's; an unknown world is 404; a run of a world not held is 409
  on every route that loads it and stays as stored; a run on changed content still warns.
- **Settings** (A): `SETTING` gives that world alone; without it, those of `site.json`.
- **`buildFor`** (B): neither variable, a further game, `SETTING` naming a stranger's world, and `SETTING`
  naming Salt Caravan, which is a game alone too.
- **`build.test.ts`** (first plan's 9): `buildAll` with both games into a temporary folder:
  `/long-weekend/` has the legal links, its own head and address, and none of Salt Caravan's sentences,
  pictures, sounds or colours; `/play/` has none of the heist's; every address in the heist's page,
  styles and scripts exists in the folder. The heist alone: no overview, legal page, host or visit count,
  and its own title as the site's name.
- **Browser storage** (B): Salt Caravan's key is `salt-caravan.run`; keeping or forgetting one game's run
  leaves the other's; the privacy page names exactly the keys in use.
- **Blueprint** (B, `test_render_blueprint.py`): each path in `site.json` has both rewrites, and
  `WORLDS_DIR` holds each of its worlds.
- **Overview** (D): its links to games are exactly `site.json`'s, each in all three places; a button shows
  *Back to …* only for the game that has a run.
- **Finished worlds** (first plan's 10): the gate above.
- **Salt Caravan unchanged through A to C:** `fixtures/prompt/` untouched, and the first plan's captures
  show no difference.

No tests for wording or layout.

## Out of Scope

- An address or a domain of the heist's own, and `/salt-caravan/` as a second address.
- Alerts, limits or spending apart per game.
- Several worlds on a stranger's site.
- Bake-off cases and the simulation harness for the heist.
- Making pictures and sounds, and their cost: the first plan's extension, steps 3 and 4.
