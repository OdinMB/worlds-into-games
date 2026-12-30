---
plan-id: complete-worlds
title: A stranger makes a whole world in one folder, with its words, pictures, sounds and look, and the tools say what is missing
status: in-progress
created: 2026-12-29
author: claude-code (AI)
repo: OdinMB/worlds-into-games
themes: [handover]
decisions:
  - ref: .context/decisions/0059-worlds-at-the-repository-root.md
  - ref: .context/decisions/0060-one-generated-file-per-world.md
  - ref: .context/decisions/0061-a-picture-by-what-it-shows.md
  - id: ADR-0062
    title: The overview, the legal pages and the visit count ship only with Salt Caravan's build
    status: rejected
    context: Those pages carry the owner's name, address, host and privacy promises, which would be false on a stranger's site.
    decision: One constant names the world the site presents; a build of any other world holds the game alone, its first page leading to it, with one link to the source code.
  - ref: .context/decisions/0063-the-player-makes-a-loop-seamless.md
type: feature
complexity: complex
---

# Complete worlds

Confirmed by Odin Mühlenbein on 2026-12-29: every decision this plan states, with the extension below.

## Extension the owner approved with the plan (2026-12-29)

The heist becomes a full world in the same paper book, not only a small example. This section wins over
the rest of the plan where they differ.

1. Milestones 1 to 12 as written, on `feat/complete-worlds`, branched from `main`.
2. Then the heist's texts grow to about Salt Caravan's extent: ten crew, about 16 items, six each of
   resting places, rites and customs, eight encounters in full, fuller guidance for the judge and a
   worked example. A few live test runs follow, for less than 10 US cents in total.
3. Stop there. The owner plays it and picks an art style from a few samples. No picture or sound is
   generated, samples included, before the owner agrees to that spending.
4. Then the full set of pictures and sounds.

The heist goes online beside Salt Caravan, on one site with one set of legal pages:
`.plans/two-games-one-site.md`, which amends this plan and wins over it where they differ. ADR-0062 is
rejected, replaced by ADR-0065 there.

## Progress

**Milestone 1, done 2026-12-29.** Baseline taken from `b949b59`, in
`C:\Users\User\AppData\Local\Temp\claude\s\586481234637\scratchpad\baseline\` (`README.txt` there):
`runs/` (the stored runs at the five moments, and a live telling), `api/` (what the server answers on
them), `pages/` (174 pages: every spread and the crew pick, as elements and as words with labels) and
`dist/` (the client as built).

- **To compare**, from the repository root: `bash <baseline>/make/capture.sh <name>`. It draws every page
  again and writes the differences to `<baseline>/<name>.diff` and `<name>-api.diff`; both must be empty.
- **Screenshots are missing**: the agent had no browser. They have to be taken from `b949b59` (its build is
  `dist/`), as `README.txt` says; the pages are drawn without a layout, so they show no size and no colour.
- **The glob holds** in dev, vitest and the Rolldown build, with a file added or removed while dev runs,
  and `server.fs.allow` refuses `server/`. No `virtual:world-files` needed. Only the part of a key after
  `/pictures/` is the same everywhere (the part before differs between dev and build, and may itself hold a
  folder of that name, so take the last one). A new file shows only where the plugin adds the world's folder to
  `server.watcher`.
- **uvicorn's reload on `client.json` holds**: about 3 s, written in place or replaced; a YAML file beside it
  causes none.
- **For milestone 11, on Windows:** uvicorn reloads by sending Ctrl+C, which reaches every process on the
  same console. So `dev.mjs` hears a SIGINT at each reload and stops everything, and npm and Vite end; an
  edit to a `.py` file does this under today's `npm run dev` too. Proven remedy: start the client with
  `detached: true, windowsHide: true` (no console of its own), and in `dev.mjs` ignore a SIGINT that comes
  with the server's line "Reloading...". The server's lines must go on being written to the terminal:
  without that, the reload hangs for half a minute or more, as it does in a background shell.

**Milestone 2, done 2026-12-29.** Worlds are in `worlds/`; ADR-0059 is in the log. Added beyond the plan:
a folder of worlds that is not there stops the server with an error naming `WORLDS_DIR`, since that is
what an installed server without the variable meets. Only Render itself can show that the new build
commands work there.

**Milestone 3, done 2026-12-29.** Each world's `generated/client.json` holds `catalogue`, `words` and `book` (title, descriptions, host, `source_url`, `colours`, `loops`), the names `world.ts`
exports. ADR-0060 is in the log and 0049 superseded.

- `colours` holds only what a world sets, so it is empty for Salt Caravan: the default palette stays in
  `index.css` alone, and milestone 7 can tell from it whether a world sets colours of its own.
- `read_book` takes the folder's name as well, for the default title. `description`, `share_description`,
  `share_alt`, `host` and `end_mark_hint` are null where a world gives none.
- `picture_style` and `sound_style` are read and stay out of `client.json`, since no page needs them.
- `SETTING` now also chooses the client's world, in dev and build; without a world's `client.json` the
  client does not start.

**Milestone 4, done 2026-12-29.** Salt Caravan's pictures are in its folder, every page asks for one by
kind and id, and a copy of the world without `pictures/` was looked at in the browser, wide and compact:
every page is whole. ADR-0061 is in the log.

- `client/src/world/` has more files than planned: `folder.ts` (`inFolder(found, folder)`: a glob's files by
  their path in the folder, for sounds as well), and for the drawings `cutPaper.tsx` (the papers) and
  `torn.ts` (their edges). `pictures.ts` also exports `bestOf`, for its test, and `prepRef(id)`, for a rite or
  custom known by its id alone.
- `beatPicture` returns `{ of, close }`: `close` says that the picture is the item held close up, with its
  frame and caption.
- The glob takes only the folders of kinds, `pictures/*/*`. The files beside them (`icon.png`, `share.jpg`)
  are milestone 7's, which serves them under `/world/`.
- A stand-in is an `svg` without a width or height, so a new rule that sizes a picture by its element has to
  name `img` and `svg`, and one that only limits its size needs a size for the `svg` (`.h-pic` in `book.css`).
  Lines 37 and 609 of that file stay as they were: neither does anything to an `svg`.
- The pages find a threshold's picture by the challenge's id, History too, and read no `picture` that the
  server sends beside it.
- The drawings name the palette's variables only (`cutPaper.tsx`), so they take on a world's colours in
  milestone 7 without a change.
- Pages compared with the baseline differ in the addresses, in the road's three marks (an `img` in place
  of an `svg`), in `draggable="false"` on the road's arch, and in the hidden bundle that keeps an empty
  loadout card's room.

**Milestone 5, done 2026-12-29.** Salt Caravan's sounds are in its folder, the book's own five in
`client/src/audio/shared/`, and a world without a sound is silent there. ADR-0063 is in the log.

- Loops are named `road`, `reading` and `background`, in `files.ts` and as files. Their lengths come from
  `book.loops`. `level`, which was 1 for all three, is gone: a loop is as loud as its file.
- The seam was tried on Salt Caravan's three files with a browser's own decoder: the jump where the loop turns
  is no larger than 0.0015 of full scale, and the blend takes 4 to 9 ms. Nobody has listened to it yet.
- `client/public/audio/` and `client/public/art/` are gone. `client/public/` holds only the site's own files,
  as milestone 8 needs it.

**Milestone 6, done 2026-12-29.** Every sentence in the table comes from the world, on the pages from
`words` in `world/world.ts` and on the server from `setting.book.words`. Pages and API answers equal
milestone 5's.

- `history/busy.ts` needed no change: an entry of the History holds only the engine's words.
- `SLOW_TO_STIR` is gone from `api/awake.ts`, which the overview loads too: that file must not import
  `world.ts`, or the overview would load the whole world.
- The night ferry fixture has a `book.yaml` with the two sentences the server says, for
  `test_other_setting.py`. Milestone 9's heist needs both in its own.

**Milestone 7, done 2026-12-29.** The play page's head, icons, share picture and colours are the world's.
The pages equal milestone 5's but for the drawn marks, whose palette colours moved from `fill` and `stroke`
into `style`, one for one.

- Salt Caravan's head has its lines as before, with the icons and the picture at `/world/…`, byte for byte
  the files the site has at `/favicon.ico` and so on.
- `og:site_name` is "Worlds into Games" for every world, since every build still has the project's site
  around the game; `playHead` takes the name, or null for a world that is a site by itself.
- `client/world/head.ts` holds the page's address and that of its files as two constants (`PLAY`,
  `WORLD_FILES`), and a world's colours stand in its page's own head. Two play pages in one build need
  these two and the `@world` alias to become a world's own.
- The lanterns' glow and `#8C8A55`, a second green of the sprig that is not in the palette, stay the same
  in every world.
- **Milestone 8 is replaced** by A and B of `.plans/two-games-one-site.md`, since the owner wants one site
  that starts two games.

**Milestone 10, done 2026-12-29.** `npm run world -- new|check|prompts|build <name>` take a stranger from an
empty folder to a list of what is left to do.

- A new world has 8 challenges, 5 crew, 6 items, 3 rites, 3 customs, 2 resting places, 3 conditions and
  2 wounds, with about 620 texts to write. Its stances, the words in `setting.yaml` and the sentences in
  `book.yaml` are ready to use. A test plays it through 8 thresholds to the end.
- More files in `world_kit/` than planned: `open_world.py` (a world or the reasons it cannot be played, for
  all four commands), `on_disk.py` (files against `assets`), `places.py` (the line of a mistake) and
  `unwritten.py`. `prompts(name, book, wanted)` takes what is missing instead of looking itself.
- Beyond the plan, `check` names an `icon.png` that is no PNG, a file name in the wrong case, a picture hidden
  by a better one, and a `picture.id` left behind when its piece got a new id. An id two pieces share
  stops the game already.
- A piece whose description still says `TO WRITE` gets no prompt: the file lists it by name.
- `client.json` is written beside itself and moved into place, with a few tries while Windows holds the
  file open.
- The loader's messages are worded for a writer, for the server's start too.

**Milestone 11, done 2026-12-29.** `npm run dev -- rehearsal <world>` plays a world while it is being written.
Tried on Windows from `new` to the end of a rehearsed road.

- **Another way than planned:** `dev.mjs` starts the server again itself, on a change to the world or to the
  server's code, and `--reload` is gone. uvicorn's own reload hung on a console of its own, and in a shared
  one its Ctrl+C reaches everything.
- `watch.mjs` is new and notices saved files, for the world's texts (`world-watch.mjs`) and the server's
  code. It looks at the disk every 0.4 seconds instead of using `fs.watch`, which on Linux loses a file that an
  editor replaces, and on some disks tells of nothing. `programs.mjs` is new too: it starts and ends the two.
- A saved text is in the game after about 8 seconds, or 15 on a busy machine: 1 to notice it, 3 for `build`,
  4 for the server. A picture shows at once.
- The client starts once the server has its port ("Uvicorn running on"), since it says "Application startup
  complete" even where the port is taken.
- With no world named, neither side is told one, as `.plans/two-games-one-site.md` needs; the texts watched
  are then Salt Caravan's (`DEFAULT_WORLD` in `dev.mjs`).
- Not tried: macOS and Linux, and closing the terminal's window instead of Ctrl+C.

**Milestone A of `two-games-one-site.md`, done 2026-12-30.** The server holds every world of
`worlds/site.json`, and a run stays in the one it was started in. ADR-0064 is in the log.

- Pages and API answers equal milestone 7's, on runs stored before the change. One such run is kept as
  `server/tests/fixtures/runs/before_worlds.json`, and a test plays it on.
- The Postgres tests passed on milestone B's commit, `031ba63` (51 passed). Nothing after it touches a store.
- A second world adds 0.3 to 0.5 s to the server's start on the owner's machine, beside 3 to 6 s of
  imports, so YAML is still read by PyYAML's own loader.
- `site_worlds` has a file of its own, `content/site.py`. The first game in `site.json` has to stay Salt
  Caravan, since a page opened before the deploy names no world; a test holds that.
- For the heist's tests: `serving(folder, *contents)` in `server/tests/api_support.py` is a server with any
  worlds. In `test_api_worlds.py` the ferry's challenges and places get names of their own, so that a view
  drawn from the wrong world shows; the heist has its own, and `_drawn_from` can then go by those.

**Milestone B of `two-games-one-site.md`, done 2026-12-30.** Without `SETTING` the client is the owner's
site, one build per game of `site.json`; with it, that world's game alone. ADR-0065 is in the log, and
milestones 1 to 8, 10 and 11 of this plan are settled.

- Pages, heads and API answers of Salt Caravan's site equal milestone 7's.
- Tried by hand with a world from `new`, removed since: alone, its build held no overview, legal page, owner's
  host or visit count; as a second game of the site, every address in its page, styles and scripts was there.
  Milestone 9's `build.test.ts` turns both into tests. `buildAll(games, outDir)` takes any list of games, so it
  needs no change of `site.json`.
- `build.mjs` is JavaScript, which `tsc` does not check: a test in TypeScript imports it by a name in a
  variable, or with a declaration of its own.
- For the two vitest projects: `buildFor({ SETTING: 'long_weekend' })` is a game alone; a game of the site is
  `buildFor({ SITE_GAME: JSON.stringify(game) })`. Vitest writes the defines `WORLD`, `WITH_SITE` and
  `PUBLIC_HOST` into `process.env` as texts, by its own code even for both projects at once: check that each
  project sees its own, and set them in its `test.env` if not.
- The gate for a finished world is there: `test_a_game_of_the_site_is_finished` in `test_world_kit.py`. So
  milestone 9 must not put the heist into `site.json`.
- For milestone D, a new game in `site.json` makes these tests fail until each is done: its two rewrites
  (`test_render_blueprint.py`), its run's key on the privacy page (`promises.test.ts`) and the gate.

**Milestone 9, done 2026-12-30 (`a091dfc`).** `worlds/long_weekend/` holds the heist's full texts, which also
settles step 2 of the extension but for its live test runs. It is not in `site.json`. The leak tests found
nothing of Salt Caravan's in it, so no code of the game changed; a word planted in a page made them fail.

- Six places in the texts were corrected, each a contradiction or an outdated comment (the follow-up file names
  them, and what a live judge may stumble over).
- The two vitest projects are in `client/vitest.config.ts`, not in `vite.config.ts`, which now exports
  `configFor(build)` for them. Each is told its own values in `test.env`, as milestone B foresaw: vitest does
  mix them otherwise.
- Each game's build is searched without the overview, which may show both games from milestone D on.
- The simulated runs of `harness/` still play Salt Caravan only.

**Milestone 12, done 2026-12-30.** The README takes a stranger from the download to a world of their own online.
Not tried: the macOS and Linux commands, and hosting another world. No new entry in the decision log: 0064 and
0065 already say what they replace, and the others' bodies are frozen.

**Still open in this plan:** the live test runs, which are milestone C of `two-games-one-site.md`, then the
art style, pictures and sounds (steps 3 and 4 of the extension).

## Problem

The overview invites people to "Try it with yours", but only a world's texts can be changed. About 21
desert sentences are fixed in the client, the ending among them, and so are all pictures, music and the
tab's title; a world without pictures shows camels, a Moorish arch and blank portraits. The way there is
hard too: broken files leave the page waiting for ever, edits go unnoticed, and nothing says what is
still missing.

## Approach

Everything that makes a world is in `worlds/<name>/`. Texts come first; pictures, sounds and look are
optional, and what is absent has a neutral stand-in. `npm run world -- new|check|prompts <name>` and
`npm run dev -- rehearsal <name>` take a stranger from nothing to finished.

```
worlds/salt_caravan/
  world.md guidance.md setting.yaml example.yaml *.yaml challenges/   as today
  book.yaml                                    the book's title, sentences, colours, styles, loops
  pictures/{crew,items,gifts,rites,customs,challenges,places}/<id>.webp (or .png)
  pictures/book/{camp,company,arch,token,set-out}.webp  {here,rest,end}-mark.svg
  pictures/{icon.png,icon.ico,icon-touch.png,share.jpg}
  sounds/{crew,encounters}/<id>.mp3  sounds/set-out.mp3
  sounds/music/{road,reading,background}.mp3
  generated/client.json                        written by the tools, committed
```

All decisions below are the agent's, confirmed by the owner as the line at the top says.

### Where worlds live (ADR-0059)

Top-level `worlds/`. *Rejected:* staying in `server/src/worlds_into_games/content/data/`. It changes one
Render service instead of two, but puts megabytes of pictures into a Python wheel, makes the client reach
into the server's insides, and sends a storyteller digging through source code.

- `settings.py` gains `WORLDS_DIR` (`Settings.worlds_dir`), by default the repository's `worlds/`, found
  from the file as `DEFAULT_RUNS_DIR` is. It exists for an *installed* server, which cannot find the
  repository; `render.yaml` sets `worlds`. The client's build always reads the repository's folder.
- By Render's documentation, without a `rootDir` commands and the publish path start at the repository
  root, and `buildFilter` paths always do. It does not say whether a static site can read outside its
  `rootDir`, so both services drop it.
- `SETTING` keeps its name and meaning, and is set on both services, in Render's dashboard, by whoever
  hosts another world.

### What the client reads (ADR-0060)

- One Vite plugin, `client/world/plugin.ts`, connects a build to one world: it sets the alias `@world`,
  `server.fs.allow`, watches the folder, fills the play page's head, and serves `/` for a world without
  the site. `vite.config.ts` passes it the world's name (`SETTING`, default `salt_caravan`).
- `client.json` is imported through the alias. Pictures and sounds are found by
  `import.meta.glob('@world/pictures/**', { query: '?url&no-inline', import: 'default', eager: true })`,
  looked up by the part of the path after `/pictures/`, WebP before PNG before SVG. There is no list to
  keep.
- **To prove first (milestone 1):** that this glob works in dev, vitest *and* the Rolldown build, for a
  folder outside `client/`, a file added while dev runs included. If the build refuses it, the plugin
  lists the folder and serves `virtual:world-files` with the same shape; nothing else changes.
- `server.fs.allow` is exactly the client's folder and the chosen world's. Never the repository root or
  `server/`, which holds `.env`.
- `tsconfig.app.json` maps `@world/*` to Salt Caravan, so `tsc` goes on checking the file's shape.
- The file is committed since Render's static build has only Node, and Node has no YAML reader without a
  new dependency (ADR-0049's reason). One file per world, so choosing a world changes nothing committed.

*Rejected:* a script that copies the chosen world into `client/public/` (stale copies, no reload).

One new development dependency, `@types/node` pinned in `client/`: types only, never shipped, and seen
only by `tsconfig.node.json`, since `npm run build` type-checks what `vite.config.ts` imports.

### The game's own sentences: `book.yaml`

Optional, and separate from `setting.yaml`: that file changes what the AI is told, this one never does.
It stays out of the content hash, so rewording a button does not mark stored runs as rolled on other
content. A strict Pydantic model holds it, with a neutral default for every field and placeholders
checked per field. Whole sentences, never nouns put into the engine's grammar.

| `words:` key | Salt Caravan (today's words, exactly) | Default |
|---|---|---|
| `slow_to_wake` | The caravan is slow to stir. This can take a minute. | The game is slow to wake. This can take a minute. |
| `not_reached` | That did not reach the caravan. Try it again. | That did not arrive. Try it again. |
| `place_lost` | The book could not find your place on the road. Choose a new crew, or reload the page to look again. | The book could not find your place. Choose a new crew, or reload the page to look again. |
| `loading` | The camels are still being loaded. Choose your five; the road opens in a minute or so. | The game is still waking. Choose your five; you can begin in a minute or so. |
| `loading_wait` | Wait until the camels are loaded | Wait until the game is awake |
| `between` | camped on the road | between two encounters |
| `camp_alt` | The camp: a tent, a fire, the well frame and a kneeling camel | Where the crew wait between encounters |
| `left_behind` / `leaves_behind` | left at camp / Leaves it at camp | left behind / Leaves it behind |
| `carries` / `carries_nothing` | What the Caravan Carries / The caravan carries nothing. | What the Crew Carry / The crew carry nothing. |
| `ahead` / `ahead_nothing` | Heard of the road ahead / Nothing heard yet of the road ahead. | Heard of what lies ahead / Nothing heard yet of what lies ahead. |
| `ahead_used_up` (server, `run/rest.py:154`) | nothing is left to find out on the road it reaches | nothing is left to find out about what lies ahead |
| `here` | You camp here | You are here |
| `end_mark` / `end_mark_hint` | the city / its gates close at the new moon | the end / (none) |
| `company_alt` | The salt caravan on the road, camels in single file | The crew on their way |
| `go_on` | The road goes on | On to what comes next |
| `rehearsal_epilogue` (server, `evals/fake_episode.py:70`) | The road goes on beyond the threshold. | There is more to come beyond the threshold. |
| `arrived_title` / `arrived` | The City / The caravan reaches the city before the gates close. | The End / The crew have made it to the end. |
| `arrived_member` | {name} walks in at the gates. | {name} is there at the end. |
| `failed_title` / `failed` | The Road Ends / Too few can walk on. The road ends at {place}. | It Ends Here / Too few can go on. It ends at {place}. |
| `failed_member` | {name} still walks. | {name} could still go on. |
| `keep_run` / `end_run` | Keep walking this road / Ends the road you are on, and you choose a new crew. | Keep playing this run / Ends this run, and you choose a new crew. |
| `sound_kinds` / `music` | Music, wind and effects / Music and wind | Music and effects / Music |

Crew, threshold, stance, gift, rite, custom, resting place, wound, Set out and the messages about rules
stay the engine's: they are the game (ADR-0052), the judge's instructions use the same words, and they
read right in a heist. *Rejected:* letting a world rename rites, customs and resting places; the stories
would still say "rite". One sentence stays where it is: `store_full` in `setting.yaml`, since moving it
would change the content hash for nothing.

`book.yaml` also has `title` (default: the folder's name in words), `description`, `share_description`,
`share_alt`, `host`, `source_url`, `colours`, `picture_style`, `sound_style` and `loops`.

### Pictures and stand-ins (ADR-0061)

`<Picture of={{ kind: 'crew', id }}>` draws the file or the stand-in of that kind; callers never see
`undefined`. *Rejected:* keeping today's tables and filling gaps with the addresses of SVG files. It
touches fewer callers, but such pictures cannot follow a world's colours, and the per-caller handling
stays.

Stand-ins are inline cut-paper drawings in the palette's colours, with `role="img"` and the label where
the picture would have an `alt`, hidden from screen readers where it is empty:

| Kind | Drawn |
|---|---|
| crew | a standing paper figure, one of three outlines and tints by the member's place in the roster, their initial on a pale disc |
| item / gift / rite / custom | the tied bundle of today / a star / a bowl / a knot |
| challenge | an open doorway with light in it |
| place, `camp` | a table with a lamp and stools |
| `arch` | a plain stage frame: two posts and a lintel |
| `set-out`, `company` | three plain paper figures walking to the right |
| `token` | a lit paper disc, grey once used |
| road marks | a pin (here), a bench (rest), a flag (end) |

Salt Caravan's tent, fire and city, drawn in `RoadBand.tsx` today, become its three SVG files. The dunes
behind the stage are torn paper ridges and stay for every world.

**A beat's picture**, first that applies: the item shown close up, if it has a file, with its frame and
caption as today; the first listed picture that has a file; the actor's file; the challenge's file; the
actor's stand-in if the actor is a crew member; the challenge's stand-in. Moods and vignettes have no
picture in any world and are passed over, as today.

### Look

- **Head of `/play/`:** `client/world/head.ts` turns `book.yaml`'s title and descriptions into the lines
  that `play/index.html` holds by hand today; the page keeps one marker for them. Salt Caravan's come out
  as they are now. For another world, canonical address, `og:url` and `og:image` are written only where
  `host` is given (and, for the picture, `share.jpg` is there), and `og:site_name` is its title. Icons
  and `share.jpg` are served and emitted as `/world/<file>`; without `icon.png` a drawn one is used.
- **Colours:** a world can set the ten named ones of `client/src/index.css` (`umber`, `mid`, `far`,
  `sand`, `ochre`, `terracotta`, `kraft`, `soot`, `sage`, `pale`). Today's palette stays the default,
  being plain paper and ink. Literals that equal one of the ten read its token instead. The eight paper
  shades become tokens with today's values, and only on a page whose world sets colours
  (`data-own-colours` on `<html>`) are they mixed from its ten:

  | Shade today | Mixed as |
  |---|---|
  | `#E4CFA9` page, upright note | 44% sand, kraft |
  | `#E9D3AC` lighter paper | 60% sand, kraft |
  | `#E0C495` card | 85% kraft, ochre |
  | `#CFB386` empty card | 70% kraft, far |
  | `#CBAE80`, `#B7976A` leaves beneath | 60% and 20% kraft, far |
  | `#C9AB7C`, `#A88758` hole | 55% kraft, far; 88% far, mid |

  The browser's bar (`theme-color`) is `#e4cfa9`, or the world's `sand`. *Rejected:* a new neutral
  default with Salt Caravan stating 18 colours, which risks its look for nothing a player would miss.
- **Not opened:** outlines, brass, wax seal, leaves, shadows, grain, typefaces, layout.

### Sound (ADR-0063)

Page turn, chip, gained, lost and grave are the engine's and move beside the code that plays them. Set
out, crew, encounters and the three loops are the world's; a missing one is silent. Tracks are named
`road`, `reading` and `background`. `book.yaml` may give a loop's `seconds` (a wrapped file, as Salt
Caravan's); without it the player blends the last two seconds into the first, so that music from any
generator can be used as it comes. *Rejected:* looping the file as it is, which leaves an audible hole
about once a minute, since an mp3 is padded with silence.

### The pages around the game (ADR-0062, rejected)

**Replaced by ADR-0065 in `.plans/two-games-one-site.md`**, on the owner's request of 2026-12-29 for one
overview that starts both games. What follows is the record of the road not taken.

The overview, the legal notice and the privacy page are the project's own site and present the demo. They
hold the owner's name, address and host. One constant in `client/world/plugin.ts`, `SITE_WORLD =
'salt_caravan'`, says which world that site presents; a key in `book.yaml` was *rejected*, since a copied
folder would carry it along. Everything follows from it, through one build-time value,
`import.meta.env.WITH_SITE`:

- `vite.config.ts` builds the three pages and copies `client/public/` only with the site. That folder then
  holds the site's files alone: the overview's own copies of its eight pictures, `og.jpg` and the icons.
- Without the site, the plugin writes a first page that leads to `/play/` (in dev, `/` redirects there),
  Settings and the gear show one link, *Source code* (`source_url`, by default this repository), and no
  visit is counted.

The overview keeps its look and claims.

### The tools

`worlds_into_games/world_kit/`, a development package beside `evals/`, called through `scripts/world.mjs`,
which finds the venv's Python on every system and starts it with UTF-8 output. Commands take plain words
and no flags, which PowerShell and npm pass on reliably.

- **`new <name>`** writes a small *complete* world that plays at once: 8 challenges, 5 crew, 2 resting
  places and the rest, each text starting `TO WRITE:` followed by what belongs there. One annotated
  template per file, the challenge's written out 8 times. The author replaces it piece by piece and can
  play at any time. *Rejected:* copying Salt Caravan (desert left over in 20 files) and empty files (which
  cannot load). Refuses a name that is taken, badly formed or an arbiter mode's.
- **`check <name>`** prints, in this order: what stops the game; texts still `TO WRITE`, by file and
  field; no `example.yaml`; pictures and sounds not there yet, with file name, size, format and what is
  shown meanwhile; files that belong to nothing (`crew/halma.webp`), with the nearest name. It ends with 1
  only for the first group.
- **`prompts <name>`** writes `worlds/<name>/prompts.md` (gitignored): for each missing picture or sound,
  its file name, size, and a ready prompt from the world's own description and its `picture_style` or
  `sound_style`. Gifts have no description, so theirs is built from name and gift. Without a style the
  engine's neutral cut-paper one is used.
- **`build <name>`** writes `generated/client.json` once the world is playable. Replaces
  `scripts/write_catalogue.py`.

All four judge a world as the server does at its start, by `playable_content`.

No calls to image or audio services: they would bring a key, a bill and a provider into the repository,
while every reader has a tool of their own. An option for the owner later. *Rejected* too: judging a
picture's proportions, transparency or colours in `check`, since a wrong one is seen at once under
`npm run dev`; the README and the prompts state what is needed.

**`npm run dev -- [live|haiku|rehearsal] [world]`**, in either order; without a world, `SETTING` from the
shell; without either, neither side gets a `SETTING`, and the client shows the overview and Salt Caravan,
whose folder is the one built and watched:

1. Runs `build`. A world that cannot be played prints its list, and dev stops with 1.
2. Starts the server with `SETTING` set, and the client once the server says its start is complete. If
   the server fails first ("Application startup failed" or a traceback, as without an OpenAI key), it
   stops; today the page then waits for ever. *Behaviour change:* a `SETTING` in `server/.env` no longer
   counts under `npm run dev`, since the client cannot see it.
3. Watches the world's folder (`fs.watch`, recursive, 200 ms debounce, `generated/` and `prompts.md`
   ignored) and runs `build` on an edit. The file it writes is what uvicorn also watches
   (`--reload-dir worlds/<name>/generated --reload-include client.json`) and Vite imports, so one good
   edit reloads both. A broken edit prints the list and writes nothing, and the last good game keeps
   running. *Rejected:* uvicorn watching the YAML itself, which takes the game down at every half-finished
   sentence.

A leftover `example.yaml` that names a stance the world lacks becomes a problem that stops the start.

### The second world

The heist from the newcomer test ships as `worlds/long_weekend/`: an example of a small world without
pictures, sounds and a worked example, with its own `book.yaml` and colours. Tests use it, and it replaces
the night ferry fixture. *Rejected:* a test-only fixture, which nobody could learn from.

### Left as it is, on purpose

- Two descriptions in the arbiter's answer format (`arbiter/episode.py:156,199`) still say "the caravan"
  to the model, never to a player. Changing them changes what Salt Caravan sends, so they wait for the
  next measured prompt change, as ADR-0052 says. The leak test names them as its one exception.
- The browser's keys for pace and sound stay `salt-caravan.pace` and `salt-caravan.sound` for every world;
  the privacy page names them. The run's key is each world's own (`two-games-one-site.md`).

## Changes

Work on a new branch `feat/complete-worlds` from `main`, so the first deploy from `main`
does not wait for any of it. `PKG` is `server/src/worlds_into_games`. Each milestone is one or more
commits with server, harness and client tests, both linters, pyright and the client build green, and
changes in the same commit every line of `CLAUDE.md`, `README.md` and `.context/` that names a path or
command it moves.

### Milestone 1: baseline and proof of the glob (small, nothing shipped)

- Play a run in rehearsal and keep its files from `server/runs/` at five moments: on the road, at a
  resting place, told, arrived, too few left. From them, capture screenshots and page text with labels of
  every spread and the crew pick at 1440x900 and 844x390, in the session scratchpad. **Every later
  milestone is compared with these**; Salt Caravan must show no difference.
- Prove the glob, and uvicorn's reload on `client.json`, in a throwaway branch.

### Milestone 2: worlds move to `worlds/` (medium, mostly moves)

| File | Change |
|---|---|
| `worlds/salt_caravan/` | `git mv` from `PKG/content/data/salt_caravan/`. |
| `PKG/settings.py`, `server/env.example`, `server/tests/test_settings.py` | `WORLDS_DIR`, `DEFAULT_WORLDS_DIR`. |
| `PKG/content/loader.py` | `setting_dir(worlds_dir, name)`; `SETTINGS_DIR` goes; `DEFAULT_SETTING_DIR` stays, built from the settings' defaults, for evals, harness and tests. |
| `PKG/api/app.py`, `scripts/write_catalogue.py` | Pass `settings.worlds_dir`. |
| `render.yaml` | Both services: no `rootDir`. Server: `pip install -r server/requirements.txt && pip install --no-deps ./server`, `WORLDS_DIR: worlds`, filter `server/**`, `worlds/**`. Site: `npm --prefix client ci && npm --prefix client run build`, publish `client/dist`, filter `client/**`, `worlds/**`. |
| `server/tests/test_render_blueprint.py` | Holds that neither service has a `rootDir`, that `WORLDS_DIR` names a folder holding the default world, and both filters. |
| `server/tests/test_other_setting.py`, `test_api_startup.py` | A `worlds_dir` in the settings in place of the patched constant. |
| `client/src/site/promises.test.ts` | The new path; `generated/` and `prompts.md` do not count as files an author writes. |
| `.context/deployment.md` | After this lands on an existing deployment, check in the dashboard that *Root Directory* is empty on both services, since Render does not say that leaving it out clears it. |

### Milestone 3: the generated file (medium)

| File | Change |
|---|---|
| `PKG/content/book.py` (new) | *Responsibility:* how a world's book looks and speaks. *Exports:* `Book`, `read_book(files, problems)`. All neutral defaults live here. |
| `PKG/content/setting.py`, `loader.py` | `Setting.book`; `book.yaml` is an optional file, left out of `_hash`. |
| `PKG/arbiter/worked_example.py`, `__init__.py` | New `example_problems(content)`, exported: today's checks of `example.yaml` and stances the world lacks. |
| `PKG/run/playable.py` (new) | *Responsibility:* whether a run can be played in a world. *Exports:* `playable_content(worlds_dir, name)`. Out of `api/app.py`, which builds an app on import and keeps its two log lines. |
| `PKG/world_kit/__init__.py`, `__main__.py`, `client_file.py` (new) | *Responsibility of `client_file`:* the client's half of a world. *Exports:* `client_file(content)`, `write_client_file(folder, content)`. `__main__` has `build` only, so far. |
| `worlds/salt_caravan/book.yaml`, `generated/client.json` (new) | Today's sentences, title, descriptions and loop lengths. |
| `client/world/plugin.ts` (new) | *Responsibility:* connects a build to one world. *Exports:* `world(name)`. Alias, `fs.allow` and watching, so far; a name without a folder stops with the names there are. |
| `client/src/world/world.ts` (new) | *Responsibility:* the chosen world's data and words, typed. *Exports:* `catalogue`, `words`, `book`, `fill(text, values)`. |
| `client/vite.config.ts`, `tsconfig.app.json`, `tsconfig.node.json`, `package.json` | The plugin; `paths`; `client/world` included, with node types; `@types/node`. |
| `client/src/api/catalogue.ts`, `catalogue.json`, `scripts/write_catalogue.py` | Deleted; importers read `world.ts`. |
| `client/index.html` | The file list gains `book.yaml`, which its test asks for. |
| `server/tests/test_catalogue_file.py` → `test_client_files.py` | Every folder in `worlds/` has a file equal to what `build` would write. |

### Milestone 4: pictures and stand-ins (large)

| File | Change |
|---|---|
| `worlds/salt_caravan/pictures/` | `git mv` from `client/public/art/`; challenge files are named by challenge id. `tableaux/` is drawn nowhere and is deleted. |
| `client/public/overview/` (new) | The eight pictures the overview shows (`og.html` uses one); `client/index.html` and `og.html` point there. The file list gains `pictures/`. |
| `client/src/world/pictures.ts` (new) | *Responsibility:* which picture shows a thing. *Exports:* `PictureRef`, `fileOf(ref)`, `refOf(pictureId)`, `beatPicture(beat, challenge)`. |
| `client/src/world/Picture.tsx`, `standIns.tsx` (new) | *Responsibility:* draw a reference; the drawings. *Exports:* `Picture`; `StandIn`. |
| `client/src/art.ts`, `art.test.ts` | Deleted; `audio/files.test.ts` no longer imports it. |
| `client/src/book/paper.tsx`, `controls.tsx`, `RoadBand.tsx` | Take references. `Glyph` and the road's three drawings move out. |
| `client/src/book/book.css:37,336,342,609,709` | Rules that place a picture by `img` also place a stand-in (`:is(img, svg)`, which weighs the same). |
| `BeatColumn.tsx`, `CardGifts.tsx`, `marks.ts`, `Picker.tsx`, `CrewSpread.tsx`, `CrewPickPage.tsx`, `EndSpread.tsx`, `TheWait.tsx`, `parts.tsx`, `WhatTheCrewSaid.tsx`, `Carriers.tsx`, `ChallengeSpread.tsx`, `LoadoutCard.tsx`, `PrepCard.tsx`, `pickers.tsx`, `HistorySpread.tsx`, `RestSpread.tsx`, `HeardAhead.tsx`, `restPicker.tsx`, `Article.tsx`, `ItemsSpread.tsx`, `RitesSpread.tsx`, `EntryReading.tsx` | References in place of addresses. Gifts can always be opened. A beat's look (`fig`, `tree`) comes from the reference's kind. |

### Milestone 5: sounds (medium)

| File | Change |
|---|---|
| `worlds/salt_caravan/sounds/` | `git mv` of crew, encounters, set-out and music, the loops renamed. |
| `client/src/audio/shared/` | `git mv` of page-turn, chip, gained, lost and grave. |
| `client/src/audio/files.ts` | Lookups by name in place of the two lists; `Track` is `road` or `reading`; a loop may be absent. |
| `client/src/audio/seam.ts` (new) | *Responsibility:* a buffer that loops without a gap. *Exports:* `seamless(samples, overlap)`, plain arrays in and out. |
| `client/src/audio/player.ts`, `track.ts` | Skip what is absent (`COMMON` holds Set out); seam a loop without `seconds`. |
| `files.test.ts`, `player.test.ts`, `track.test.ts`, `client/index.html` | The new names; the file list gains `sounds/`. |

### Milestone 6: words (medium)

| File | Change |
|---|---|
| The client files with lines in the table above, `api/awake.ts` and `api/client.ts` among them | Words from `world.ts`. `history/busy.ts` measures the same words the entry shows. |
| `PKG/run/rest.py`, `PKG/evals/fake_episode.py` | Their one line each from `setting.book`. |
| `PKG/api/app.py` | The API's title is "Worlds into Games"; no player sees it. |

### Milestone 7: head and colours (medium)

| File | Change |
|---|---|
| `client/world/head.ts` (new) | *Responsibility:* the lines a world puts into the play page's head. *Exports:* `playHead(book, options)`, a pure function that escapes what it writes. |
| `client/world/plugin.ts`, `client/play/index.html` | Fills the one marker; serves and emits `/world/<file>`. |
| `worlds/salt_caravan/pictures/` | Copies of the site's icons and `og.jpg` as `icon.*`, `icon-touch.png`, `share.jpg`. |
| `client/src/index.css`, `book/book.css`, `book/uprightNote.css`, `crew/crew.css`, `Tabs.tsx`, `paper.tsx` | The tokens above. SVG colours go through `style`, not attributes. |
| `client/src/site/promises.test.ts` | "A shared link" reads the game's head from `playHead` on Salt Caravan's file. |

### Milestone 8: replaced

By milestones A (the server plays several worlds) and B (one build per game) of
`.plans/two-games-one-site.md`.

### Milestone 9: the heist and the leak tests (medium)

| File | Change |
|---|---|
| `worlds/long_weekend/` (new) | The newcomer test's world, from `worlds-into-games-pm/artifacts/second-world/long_weekend/`, read through and corrected, plus `book.yaml` with sentences and colours, and no `host`. |
| `server/tests/test_other_setting.py`, `test_api_worlds.py`, `test_api_startup.py` | On the heist; `ferry_support.py` and `fixtures/night_ferry/` deleted (`put_shipped`, its copy of Salt Caravan without pictures, stays somewhere). On one server with two worlds, a run in the heist also has only its own crew. |
| `client/vite.config.ts` | Two vitest projects, `buildFor({})` for every test and `buildFor({ SETTING: 'long_weekend' })` for `*.otherworld.test.*`. |
| `client/world/build.test.ts` (new) | Builds the heist alone, and the site with both games, into temporary folders and reads what is there (`two-games-one-site.md`, "Tests"). |

### Milestone 10: `new`, `check`, `prompts` (large)

| File | Change |
|---|---|
| `PKG/world_kit/assets.py` (new) | *Responsibility:* every picture and sound a world can have: path, size, format, where it shows, its description. *Exports:* `Asset`, `assets(content)`. |
| `PKG/world_kit/check.py`, `prompts.py`, `scaffold.py`, `template/` (new) | *Exports:* `report(worlds_dir, name)`; `prompts(content)`; `new_world(worlds_dir, name)`. |
| `scripts/world.mjs`, `scripts/venv.mjs` (new), `package.json`, `.gitignore` | The `world` script; the venv lookup `dev.mjs` shares; `worlds/*/prompts.md`. |

The test that a world's files are exactly its assets runs over the worlds of `worlds/site.json`, and also asks
for an `example.yaml` and no `TO WRITE`: it is the gate for a game on the site. `icon.ico` and
`icon-touch.png` are optional.

Sizes, from the style kit: crew 1024x1536; items, gifts, rites, customs and `token` 1024x1024; challenges,
places, `camp`, `arch` and `set-out` 1536x1024; `company` 3072x1024; `icon.png` 512x512; `share.jpg`
1200x630. WebP or PNG with a transparent background; sounds mp3.

### Milestone 11: `npm run dev` (medium)

| File | Change |
|---|---|
| `scripts/dev-args.mjs` (new) | *Responsibility:* which arbiter and world a command line asks for. *Exports:* `readArgs(args, env, worlds)`. |
| `scripts/world-watch.mjs` (new) | *Responsibility:* rebuild a world's file as its folder changes. *Exports:* `buildWorld(name)`, `watchWorld(name)`. |
| `scripts/dev.mjs` | Goes on supervising the two processes only; the client waits for the server's start. |
| `package.json` | `test:scripts`, which is `node --test scripts/`: Node's own runner, no dependency. |

### Milestone 12: documents (small)

| File | Change |
|---|---|
| `README.md` | "Build another world" rewritten: install on Windows, macOS and Linux; `new`; play it in rehearsal; replace texts (what a challenge holds, in numbers: 3 variants each of three parts, 2 wound cards, a note per condition); `check`; `prompts`; pictures and sounds; look; live stories and their cost; putting it online (`SETTING` in the dashboard of both services, which gives that game alone, `host` in `book.yaml`, the address behind `/api/*` in `render.yaml`, your own legal pages). |
| `client/index.html` | "only the book's look and the pictures are still the desert's" becomes "Add pictures, music and sounds when you have them; the game plays without." |
| `CLAUDE.md`, the style skill | The rule that no world's words stand in client code. The skill's style block moves to Salt Caravan's `picture_style`, and the skill points there. |
| `concept/decisions.md` | One entry: the owner's request in his words, the agent's choices apart; and his request of 2026-12-29 for both games on the overview, in his words. |
| `.context/decisions/` | ADR-0059, 0060, 0061 and 0063, promoted, and 0049 superseded: done. ADR-0064 and ADR-0065 come with A and B of `two-games-one-site.md`; each says which part of an older entry it replaces, since an accepted entry's body is frozen. |

## Tests

- **Loader and book:** an unknown key, a placeholder a field does not take, a colour that is no colour; no
  `book.yaml` gives the defaults; `book.yaml` does not change the content hash.
- **Playable:** an example naming a stance the world lacks is refused.
- **Pictures** (`pictures.test.ts`, `Picture.test.tsx`): the file wins over the stand-in, WebP over PNG;
  each kind without a file draws something with a name; every step of the order for a beat; a gift without
  a picture can be opened.
- **Sound:** absent effects and loops play nothing and throw nothing; `seamless` joins end and start
  without a jump and shortens by the overlap.
- **Head:** with and without `host` and `share.jpg`; a title with a quote and an ampersand; Salt Caravan's
  equals today's lines.
- **Assets:** those of Salt Caravan are exactly the files in its `pictures/` and `sounds/` (server), and
  the client reaches every one of these files, so `check` never asks for a file the game does not show.
- **Another world, server** (`test_other_setting.py`): the prompts, `client.json` and every answer of a
  whole rehearsed road through the heist hold none of the words caravan, camel, desert, salt or oasis.
- **Another world, client:** `build.test.ts` finds in the built folder none of those words, no Salt
  Caravan sentence that differs from the default, none of its pictures or sounds, no overview or legal
  page and not the owner's host; `salt-caravan.pace` and `salt-caravan.sound` are the one exception. In `*.otherworld.test.*`, crew
  pick, road and both endings render with no `img` without a source and no empty picture.
- **Tools:** `new` gives a world that loads, plays a rehearsed road and is reported as unwritten; `check`
  on a folder with a missing and a misnamed picture names each; a prompt holds the piece's description
  and the world's style; `build` writes nothing for a world that cannot be played.
- **Dev** (`scripts/*.test.mjs`): arguments in both orders, neither, an unknown word; `SETTING` from the
  shell. By hand on Windows: broken world at start, missing key, broken edit, mended edit, added picture.
- **Salt Caravan unchanged:** `fixtures/prompt/` untouched; the catalogue inside its `client.json` equals
  today's `catalogue.json`; milestone 1's captures show no difference.

No tests for wording, colours or sizes themselves.

## Out of Scope

- Calls to image or audio services; pictures or sounds for the heist.
- Other counts (crew of five, eight thresholds, three variants), typefaces, layouts, other languages.
- The two words in the arbiter's answer format, and any paid run. How well the live judge tells the heist
  is untested; one road costs about a cent and is the owner's to run.
- Hosting help beyond the README's paragraph.
- Bake-off cases and the simulation harness for other worlds.
