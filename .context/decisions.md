# Decision log

The repository's architectural decisions, oldest first. Each decision lives in its own file under
`.context/decisions/`; this index lists them by title. Unlike the rest of `.context/`, the log is a
historical record: entries are appended and never rewritten. An accepted entry that no longer holds
is superseded by a later one, and both stay, the older one marked as superseded.

To add one: take the next free id, counting the ids listed here and the stub ids in every plan
under `.plans/` and `.plans/completed/` (which is why an id can be missing from this list); create
its file, `.context/decisions/NNNN-<short-slug>.md`; and add its line at the bottom of this list.

- [ADR-0001 · The episode schema is static; encounter ids are checked and repaired by the server](decisions/0001-static-episode-schema.md)
- [ADR-0002 · One arbiter call per encounter; the server repairs and clamps instead of re-rolling](decisions/0002-one-arbiter-call-per-encounter.md)
- [ADR-0003 · Game content is YAML inside the package, one global id space, validated at load](decisions/0003-content-yaml-one-id-space.md)
- [ADR-0004 · Clues and rumours point at part variants, and their truth is derived from the roll](decisions/0004-belief-truth-from-the-roll.md)
- [ADR-0005 · Each turn ends with one authored consequence the arbiter picks and the server checks; there is no grade](decisions/0005-consequences-per-turn.md)
- [ADR-0006 · The ask is met or unmet, steadiness counts an encounter's kinds in any order, and misplaced real ids are repaired](decisions/0006-met-or-unmet-steady-by-kinds.md)
- [ADR-0007 · Gates 1 and 4 judge a call's picks over the encounter, in any order of the turns](decisions/0007-accuracy-and-grandiosity-over-the-encounter.md)
- [ADR-0008 · The server checks a crossing against the thing its cost needs and a pick against the recorded ask](decisions/0008-picks-checked-against-what-they-need.md) — superseded by ADR-0013
- [ADR-0009 · Gates 2 and 3 count calls as one outcome when their losses match and their gains differ by at most one](decisions/0009-steady-within-one-gain.md)
- [ADR-0010 · A grave entry can need the ask met on its own turn, and a crossing of its line on an unmet turn is invented](decisions/0010-grave-needs-the-ask-met-on-its-turn.md) — superseded by ADR-0013
- [ADR-0011 · Gate 5 counts a stale Spent apart, lets a fired cost handle another member's item, and repairs a trait as a target](decisions/0011-gate-5-counts-only-inventions.md) — superseded by ADR-0029
- [ADR-0012 · The engine runs every tier on one provider and keeps no backup model on another](decisions/0012-no-backup-model.md)
- [ADR-0013 · The server keeps only guardrails, each stated to the arbiter; what a cost needs and when a line opens move to the evals](decisions/0013-guardrails-stated-deciders-measured.md)
- [ADR-0014 · Gate 5 tolerates inventions in at most 2% of ok episodes, none of whose drop changed a gain or loss](decisions/0014-gate-5-tolerates-graceful-inventions.md)
- [ADR-0015 · A real id in the wrong form, field or hands is misplaced, not invented; a beat naming a thing the scene lacks is dropped](decisions/0015-real-ids-misplaced-and-unheld-things-invented.md)
- [ADR-0016 · A run is one JSON file, written whole after each change, its randomness drawn from one seed](decisions/0016-run-as-one-json-file-from-one-seed.md)
- [ADR-0017 · The run engine is its own package, run/, and uses only the arbiter package's exports](decisions/0017-run-engine-package-uses-arbiter-exports.md)
- [ADR-0018 · Beats stream as each is written, through the same turn repair the whole episode uses](decisions/0018-beats-stream-through-the-same-turn-repair.md)
- [ADR-0019 · A telling is a server task, followed over server-sent events, and nothing is saved until it ends](decisions/0019-telling-as-server-task-followed-over-sse.md)
- [ADR-0020 · A telling is retried on the same model at most three times; an invalid detail is an invention as gate 5 counts it](decisions/0020-telling-retried-three-times-inventions-as-gate-5.md)
- [ADR-0021 · The client receives only what the player may know, projected on the server](decisions/0021-client-sees-only-what-the-player-may-know.md)
- [ADR-0022 · Development stand-ins for the arbiter: a keyless rehearsal and Claude Haiku through the Claude Code CLI](decisions/0022-development-stand-in-arbiters.md) — superseded by ADR-0025
- [ADR-0023 · Consequences land on the run in one place; the night reads the night, not the record](decisions/0023-consequences-land-on-the-run-in-one-place.md) — superseded by ADR-0029
- [ADR-0024 · The book's stylesheet is the prototype's, ported whole over the Tailwind tokens](decisions/0024-book-css-ported-from-the-prototype.md)
- [ADR-0025 · The live arbiter is the default everywhere, and a live server without an OpenAI key refuses to start](decisions/0025-live-arbiter-by-default.md)
- [ADR-0026 · Entries whole on a wide book and Read chips on a narrower one are both drawn and switched by the book's container query](decisions/0026-whole-or-chip-by-container-query.md)
- [ADR-0027 · The book turns a page per spread, not per hash; choosing a crew member redraws the Crew spread's right page in place](decisions/0027-page-turn-per-spread-not-per-hash.md)
- [ADR-0028 · A small pictured mark names itself in the cue tag and opens a reading on press; the book has no separate tooltip](decisions/0028-pictured-mark-names-itself-and-opens-a-reading.md)
- [ADR-0029 · Spent, rest and the night's four consequence effects retire from content, arbiter and run; four effects remain](decisions/0029-spent-and-the-nights-effects-retire.md)
- [ADR-0030 · Resting places are fixed content rolled onto the road, with a closed table of action kinds the run applies](decisions/0030-resting-places-rolled-onto-the-road.md)
- [ADR-0031 · What the crew know of the road ahead is kept once on the run by threshold and shown for each threshold recon reached](decisions/0031-road-ahead-known-once-on-the-run.md)
- [ADR-0032 · Every road draws at least one resting place that offers a tend; a draw without one is drawn again](decisions/0032-every-road-draws-a-place-that-tends.md)
- [ADR-0035 · A spread's client-only styles live beside its component; book.css keeps the prototype port and the shared rules](decisions/0035-spread-styles-beside-their-components.md)
- [ADR-0036 · A crossed threshold's rolled parts, hook and deciding lines stay on the server; the told page sums up the crossing](decisions/0036-no-reveal-after-a-crossing.md)
- [ADR-0037 · Each crew member brings one fixed starting item, named in content, and a run starts with no spares](decisions/0037-each-member-brings-a-fixed-starting-item.md)
- [ADR-0038 · A resting place's price is paid with any spare or carried item the player picks](decisions/0038-player-picks-what-pays-at-a-resting-place.md)
- [ADR-0039 · Loadout gift badges and the item show their details in a hover and focus tip; a press reaches the same words](decisions/0039-loadout-tips-on-hover-and-focus.md)
- [ADR-0040 · An arbiter model built for a call has the provider SDK's retries off; the caller's loop is the only retry layer](decisions/0040-arbiter-sdk-retries-off.md)
- [ADR-0041 · The reader's place is client state held above the page turn, and a step's extra spreads are leaves of one route](decisions/0041-reader-place-held-above-the-page-turn.md)
- [ADR-0042 · A step's beats are packed into fixed top-anchored columns from measured heights](decisions/0042-beats-packed-into-top-anchored-columns.md)
- [ADR-0043 · The Challenge's chosen rite and custom are drawn once in fixed slots, their words cut to a few lines above 860px](decisions/0043-chosen-rite-and-custom-in-fixed-slots.md)
- [ADR-0044 · A step's right page stacks its overflow beats above the stage, and the step's ending in a fixed room right under it](decisions/0044-right-page-beats-above-the-stage.md)
- [ADR-0045 · The step pages get the reader from a context that each page-turn frame provides with its own snapshot](decisions/0045-reader-given-by-context-per-frame.md)
- [ADR-0046 · Production keeps each run whole as JSON in one Postgres table; development and tests keep files](decisions/0046-production-runs-in-one-postgres-table.md)
- [ADR-0047 · Store calls run in worker threads, and each run's load-to-save sequence holds that run's lock](decisions/0047-store-calls-in-threads-under-a-run-lock.md)
- [ADR-0048 · A run is reached only by its random id, which the player's browser remembers](decisions/0048-run-reached-only-by-its-random-id.md)
- [ADR-0049 · The catalogue ships in the client as a committed JSON file that a server test holds to the content](decisions/0049-catalogue-ships-with-the-client.md) — superseded by ADR-0060
- [ADR-0050 · The client waits for a real health answer before any request, and after a failed action re-reads the run instead of sending it again](decisions/0050-client-wakes-the-server-and-never-resends.md)
- [ADR-0051 · Set out names the threshold the page shows, and the server refuses it when the run has gone on](decisions/0051-set-out-names-its-threshold.md)
- [ADR-0052 · A setting is one folder chosen by name, and its texts go into fixed places of the engine's prompt](decisions/0052-a-setting-is-one-folder-chosen-by-name.md)
- [ADR-0053 · An encounter carries its setting, so its prompt, its repair and its grading always read the same one](decisions/0053-an-encounter-carries-its-setting.md)
- [ADR-0054 · Owner alerts go to ntfy from one entry point, throttled by one Postgres row per kind, without a settings page](decisions/0054-owner-alerts-through-ntfy.md)
- [ADR-0056 · The site is four HTML entries of one Vite build, and only the game's entry loads React](decisions/0056-four-html-entries-only-the-game-loads-react.md)
- [ADR-0057 · The game's sound is one Web Audio player that loops wrapped mp3 buffers and drops what it cannot play in time](decisions/0057-one-web-audio-player-with-wrapped-loops.md)
- [ADR-0058 · What the player does sounds where it happens; what comes to lie open sounds once its page has landed](decisions/0058-presses-sound-at-once-pages-once-landed.md)
- [ADR-0059 · Worlds live in worlds/ at the repository root, and both Render services build from the root](decisions/0059-worlds-at-the-repository-root.md)
- [ADR-0060 · What the client needs of a world is one generated file in its folder, held to its sources by a test](decisions/0060-one-generated-file-per-world.md)
- [ADR-0061 · The client asks for a picture by what it shows and always gets one, the world's or a drawn stand-in](decisions/0061-a-picture-by-what-it-shows.md)
- [ADR-0063 · A loop without a given length is made seamless by the player](decisions/0063-the-player-makes-a-loop-seamless.md)
- [ADR-0064 · Both games run on one site and one server, and each run names its world](decisions/0064-one-site-one-server-and-each-run-names-its-world.md)
- [ADR-0065 · Each game is a build of its own, and only a build without SETTING is the owner's site](decisions/0065-each-game-is-a-build-of-its-own.md)
- [ADR-0066 · A look of the book ships with the client, a world picks it by name, and a build holds only that one](decisions/0066-a-world-picks-a-look-by-name.md)
- [ADR-0067 · Words take their colour from the paper they lie on, through inherited variables](decisions/0067-words-take-their-colour-from-their-paper.md)
- [ADR-0068 · A world names its rites and customs once, and the judge's answer form is worded per world](decisions/0068-a-world-names-its-rites-and-customs.md)
- [ADR-0069 · The client's hand-kept types are held to sample answers the server's tests write and commit](decisions/0069-the-clients-types-are-held-to-sample-answers.md)
- [ADR-0070 · Only the 200 telling feeds that closed last are kept for a page that reloads](decisions/0070-only-the-newest-closed-feeds-are-kept.md)
- [ADR-0071 · A kept story is one self-contained HTML file made in the player's browser](decisions/0071-a-kept-story-is-one-file-made-in-the-browser.md)
- [ADR-0072 · The wait before a telling is a state of the reader, left only by the player](decisions/0072-the-wait-is-left-by-the-player.md)
